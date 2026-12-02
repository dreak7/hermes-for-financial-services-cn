#!/usr/bin/env bash
# claude-ashare 开源初始化脚本
# 用法: bash scripts/init-repo.sh <your-github-username> <your-name>
# 例: bash scripts/init-repo.sh jwangkun "Your Name"

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$SCRIPT_DIR"

USERNAME="${1:?用法: $0 <github-username> <your-name>}"
if [[ ! "$USERNAME" =~ ^[A-Za-z0-9]([A-Za-z0-9-]{0,37}[A-Za-z0-9])?$ ]]; then
  echo "❌ 无效的 GitHub 用户名（仅允许字母、数字和连字符）: $USERNAME" >&2
  exit 1
fi
NAME="${2:-$USERNAME}"
REPO="hermes-for-financial-services-cn"
REPO_URL="https://github.com/${USERNAME}/${REPO}.git"

echo "🚀 初始化开源仓库"
echo "   用户名: $USERNAME"
echo "   仓库名: $REPO"
echo "   地址:   $REPO_URL"
echo ""

# 1. 替换 README 和 LICENSE 里的占位符（字面量替换，兼容 macOS 与 Linux 且避免 sed 注入）
echo "📝 替换占位符..."
python3 - "$USERNAME" "$NAME" <<'PY'
import sys
from pathlib import Path

username, name = sys.argv[1], sys.argv[2]
for filename, old, new in (
    ("README.md", "your-username", username),
    ("LICENSE", "your-name", name),
):
    path = Path(filename)
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace(old, new), encoding="utf-8")
PY
echo "   ✅ README.md 和 LICENSE 已更新"

# 2. 初始化 git
if [ -d .git ]; then
  echo "   ⏭️  .git 已存在，跳过 init"
else
  git init
  echo "   ✅ git init 完成"
fi

# 3. 设置 gitignore（如果不存在）
if [ -f .gitignore ]; then
  echo "   ⏭️  .gitignore 已存在，跳过"
else
  cat > .gitignore << 'GITIGNORE'
# Python
__pycache__/
*.pyc
*.pyo
.venv/
venv/
.env
.env.local

# Node
node_modules/
package-lock.json

# macOS
.DS_Store
.AppleDouble
.LSOverride

# IDE
.idea/
.vscode/
*.swp
*.swo

# Secrets
*.key
*.pem
secrets/
GITIGNORE
  echo "   ✅ .gitignore 创建完成"
fi

# 4. 首次 commit
git add README.md LICENSE .gitignore
for target in agent-plugins/ managed-agent-cookbooks/ vertical-plugins/ \
              mcp-servers/ scripts/ .claude-plugin/ CLAUDE.md hermes/ tests/; do
  if [ -e "$target" ]; then
    git add "$target"
  fi
done

if git diff --cached --quiet 2>/dev/null; then
  echo "   ⏭️  没有新的文件要 commit"
else
  git commit -m "feat: 初始化 hermes-for-financial-services-cn 开源仓库"
  echo "   ✅ 首次 commit 完成"
fi

# 5. 添加 remote（如果不存在）
if git remote get-url origin >/dev/null 2>&1; then
  CURRENT=$(git remote get-url origin)
  echo "   ⏭️  remote origin 已存在: $CURRENT"
else
  git remote add origin "$REPO_URL"
  echo "   ✅ remote origin 已添加: $REPO_URL"
fi

# 6. 设置主分支名
git branch -M main

echo ""
echo "═══════════════════════════════════════════"
echo "✅ 本地仓库准备完毕！"
echo ""
echo "接下来："
echo ""
echo "  1. 在 GitHub 网页上创建空仓库:"
echo "     https://github.com/new"
echo "     仓库名: $REPO"
echo "     不要勾选 'Add a README' 和 '.gitignore'"
echo ""
echo "  2. 推代码:"
echo "     git push -u origin main"
echo ""
echo "═══════════════════════════════════════════"