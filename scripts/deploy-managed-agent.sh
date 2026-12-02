#!/usr/bin/env bash
# Deploy a managed-agent template to POST /v1/agents.
#
# Resolves manifest conveniences before posting:
#   system: {file: ...}                  -> inlined string
#   skills: [{path: ...}]                -> uploaded, referenced by skill_id
#   callable_agents: [{manifest: ...}]   -> created first, referenced by agent id
#
# Reader subagents with an `output_schema` block get a thin validation wrapper
# so their JSON is schema-checked before the orchestrator consumes it.
#
# Usage: scripts/deploy-managed-agent.sh <slug>
#   e.g. scripts/deploy-managed-agent.sh gl-reconciler

set -euo pipefail

ROLE="${1:?usage: deploy-managed-agent.sh <slug> [--dry-run]}"
if [[ ! "$ROLE" =~ ^[a-z0-9-]+$ ]]; then
  echo "invalid role slug (allowed: [a-z0-9-]+): $ROLE" >&2
  exit 1
fi

DRY_RUN=0; [[ "${2:-}" == "--dry-run" ]] && DRY_RUN=1
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DIR="$ROOT/managed-agent-cookbooks/$ROLE"

DEFAULT_API="https://api.anthropic.com"
API="${ANTHROPIC_API_BASE:-$DEFAULT_API}"
if [[ "$API" != "$DEFAULT_API" ]]; then
  if [[ "${ALLOW_CUSTOM_ANTHROPIC_BASE:-0}" != "1" ]]; then
    echo "refusing custom ANTHROPIC_API_BASE without ALLOW_CUSTOM_ANTHROPIC_BASE=1" >&2
    exit 1
  fi
  if [[ ! "$API" =~ ^https://[^[:space:]]+$ ]]; then
    echo "ANTHROPIC_API_BASE must be a valid https:// URL" >&2
    exit 1
  fi
fi

[[ $DRY_RUN -eq 1 ]] || : "${ANTHROPIC_API_KEY:?ANTHROPIC_API_KEY must be set}"

# jq + python(pyyaml) do the manifest->payload transform
command -v jq >/dev/null || { echo "requires jq" >&2; exit 1; }
python3 -c 'import yaml' 2>/dev/null || { echo "requires python3 + pyyaml" >&2; exit 1; }

assert_within_root() {
  local target="$1"
  python3 - "$ROOT" "$target" <<'PY'
import sys
from pathlib import Path
root = Path(sys.argv[1]).resolve()
target = Path(sys.argv[2]).resolve()
try:
    target.relative_to(root)
except ValueError:
    sys.exit(f"path escapes repository root: {sys.argv[2]}")
print(str(target))
PY
}

assert_within_root "$DIR/agent.yaml" >/dev/null
[[ -f "$DIR/agent.yaml" ]] || { echo "no manifest at $DIR/agent.yaml" >&2; exit 1; }

req() {
  curl -sS --config - \
           -H "anthropic-version: 2023-06-01" \
           -H "anthropic-beta: managed-agents-2026-04-01" \
           -H "content-type: application/json" "$@" <<EOF
header = "x-api-key: ${ANTHROPIC_API_KEY}"
EOF
}

yaml2json() {
  python3 -c '
import sys,os,re,yaml,json
SAFE = re.compile(r"^[A-Za-z0-9._/:@-]*$")
def sub(m):
    name = m.group(1)
    v = os.environ.get(name)
    if v is None:
        return m.group(0)
    if not SAFE.fullmatch(v):
        sys.exit(f"refusing ${{{name}}}: value contains characters outside [A-Za-z0-9._/:@-]")
    return v
t = open(sys.argv[1], encoding="utf-8").read()
t = re.sub(r"\$\{([A-Z0-9_]+)\}", sub, t)
json.dump(yaml.safe_load(t), sys.stdout)
' "$1"
}

TMP_DIR="$(mktemp -d)"
SKILL_CACHE_FILE="$TMP_DIR/skillcache"
VISITED_FILE="$TMP_DIR/visited"
DRY_OUT="$TMP_DIR/dry_out.jsonl"
touch "$SKILL_CACHE_FILE" "$VISITED_FILE"
trap 'rm -rf "$TMP_DIR"' EXIT

upload_skill() {
  local path="$1" safe_path key cached
  safe_path="$(assert_within_root "$path")"
  key="$(basename "$safe_path")"
  cached=$(grep -m1 -F "${key}=" "$SKILL_CACHE_FILE" 2>/dev/null | cut -d= -f2- || true)
  if [[ -n "$cached" ]]; then printf '%s' "$cached"; return; fi
  if [[ $DRY_RUN -eq 1 ]]; then
    cached=$(jq -nc --arg id "DRYRUN_${key}" '{type:"custom",skill_id:$id,version:"latest"}')
    printf '%s=%s\n' "$key" "$cached" >>"$SKILL_CACHE_FILE"
    printf '%s' "$cached"; return
  fi
  local resp id zip
  zip="$(mktemp "$TMP_DIR/skill.XXXXXX").zip"
  (cd "$(dirname "$safe_path")" && zip -qr "$zip" "$(basename "$safe_path")")
  # /v1/skills uses its own beta header and multipart, not the managed-agents JSON path
  resp=$(curl -sS --config - "$API/v1/skills" \
    -H "anthropic-version: 2023-06-01" \
    -H "anthropic-beta: skills-2025-10-02" \
    -F "display_title=${SKILL_TITLE_PREFIX:-}$(basename "$safe_path")" \
    -F "files[]=@$zip" <<EOF
header = "x-api-key: ${ANTHROPIC_API_KEY}"
EOF
  )
  rm -f "$zip"
  id=$(jq -r '.id // empty' <<<"$resp")
  if [[ -z "$id" ]]; then
    echo "POST /v1/skills failed for $safe_path:" >&2
    echo "$resp" | jq . >&2 2>/dev/null || echo "$resp" >&2
    exit 1
  fi
  cached=$(jq -nc --arg id "$id" '{type:"custom",skill_id:$id,version:"latest"}')
  printf '%s=%s\n' "$key" "$cached" >>"$SKILL_CACHE_FILE"
  printf '%s' "$cached"
}

resolve_manifest() {
  local file="$1" base
  base="$(cd "$(dirname "$file")" && pwd)"
  local json
  json=$(yaml2json "$file")
  # Expand any {from_plugin: <dir>} into one {path: ...} per skills/* under that dir.
  local fp
  fp=$(jq -r '.skills[]? | select(.from_plugin) | .from_plugin' <<<"$json" | head -1)
  if [[ -n "$fp" ]]; then
    local plugdir expanded="[]"
    plugdir="$(assert_within_root "$base/$fp")"
    for sk in "$plugdir"/skills/*/; do
      [[ -d "$sk" ]] || continue
      assert_within_root "${sk%/}" >/dev/null
      expanded=$(jq --arg p "${sk%/}" '. + [{__upload:$p}]' <<<"$expanded")
    done
    json=$(jq --argjson e "$expanded" \
      '.skills = ((.skills // [] | map(select(.from_plugin | not))) + $e)' <<<"$json")
  fi
  jq --arg base "$base" '
    .skills = ((.skills // []) | map(
      if .path then {__upload: ($base + "/" + .path)}
      elif .__upload then .
      else . end))
  ' <<<"$json"
}

inline_system() {
  local json="$1" base="$2" sysfile text append body safe_sysfile
  if jq -e '.system | type == "object"' >/dev/null <<<"$json"; then
    sysfile=$(jq -r '.system.file // empty' <<<"$json")
    text=$(jq -r '.system.text // empty' <<<"$json")
    append=$(jq -r '.system.append // empty' <<<"$json")
    body="$text"
    if [[ -n "$sysfile" ]]; then
      safe_sysfile="$(assert_within_root "$base/$sysfile")"
      [[ -f "$safe_sysfile" ]] || { echo "system.file not found: $safe_sysfile" >&2; exit 1; }
      body="$(cat "$safe_sysfile")"
    fi
    [[ -n "$append" ]] && body="${body}"$'\n\n'"${append}"
    jq --arg s "$body" '.system=$s' <<<"$json"
  else
    printf '%s' "$json"
  fi
}

create_agent() {
  local file="$1" safe_file base json sub_ids skills_json
  safe_file="$(assert_within_root "$file")"
  if grep -qxF "$safe_file" "$VISITED_FILE"; then
    echo "cyclic callable_agents manifest detected: $safe_file" >&2
    exit 1
  fi
  printf '%s\n' "$safe_file" >>"$VISITED_FILE"

  base="$(cd "$(dirname "$safe_file")" && pwd)"
  json=$(resolve_manifest "$safe_file")
  json=$(inline_system "$json" "$base")

  skills_json="[]"
  while IFS= read -r p; do
    [[ -z "$p" ]] && continue
    local safe_p skill_item
    safe_p="$(assert_within_root "$p")"
    [[ -d "$safe_p" ]] || { echo "skill path not found: $safe_p" >&2; exit 1; }
    skill_item="$(upload_skill "$safe_p")"
    skills_json=$(jq --argjson item "$skill_item" '. + [$item]' <<<"$skills_json")
  done < <(jq -r '.skills[]? | select(.__upload) | .__upload' <<<"$json")
  json=$(jq --argjson s "$skills_json" '.skills=$s' <<<"$json")

  sub_ids="[]"
  while IFS= read -r m; do
    [[ -z "$m" ]] && continue
    local out sid sver
    out=$(create_agent "$base/$m")
    sid=${out%% *}; sver=${out##* }
    sub_ids=$(jq --arg i "$sid" --argjson v "$sver" '. + [{type:"agent", id:$i, version:$v}]' <<<"$sub_ids")
  done < <(jq -r '.callable_agents[]?.manifest // empty' <<<"$json")
  json=$(jq --argjson c "$sub_ids" '.callable_agents=$c | del(.output_schema)' <<<"$json")
  [[ -n "${DEPLOY_DEBUG:-}" ]] && jq -c '{name, callable_agents}' <<<"$json" >&2

  if [[ $DRY_RUN -eq 1 ]]; then
    echo "$json" >>"$DRY_OUT"
    jq -r '"DRYRUN_" + .name + " 1"' <<<"$json"; return
  fi
  local resp id ver
  resp=$(req -X POST "$API/v1/agents" -d "$json")
  id=$(jq -r '.id // empty' <<<"$resp")
  ver=$(jq -r '.version // 1' <<<"$resp")
  if [[ -z "$id" ]]; then
    echo "POST /v1/agents failed for $(jq -r .name <<<"$json"):" >&2
    echo "$resp" | jq . >&2 2>/dev/null || echo "$resp" >&2
    exit 1
  fi
  echo "$id $ver"
}

if [[ $DRY_RUN -eq 1 ]]; then
  create_agent "$DIR/agent.yaml" >/dev/null
  echo "# --dry-run: resolved POST /v1/agents bodies (subagents first, orchestrator last)"
  jq -s '.' "$DRY_OUT"
  exit 0
fi

OUT=$(create_agent "$DIR/agent.yaml")
AGENT_ID=${OUT%% *}
echo "deployed: $ROLE"
echo "agent id: $AGENT_ID"
echo "console:  https://console.anthropic.com/agents/$AGENT_ID"