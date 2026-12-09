# Hermes Agent 兼容层

本目录包含面向 **Hermes Desktop / Hermes Agent** 独立维护的 **68 个 Hermes Skills**（63 个单点业务技能 + `research/` 下 5 个端到端编排型 Workflow Skills，其中 `fund-admin/` 5 个重名技能已重命名为 `china-fund-*` 以消除全局命名冲突）。原始 Claude 插件、四个 MCP 服务及默认数据接口均未修改。

## 适配范围

- **全面重写 `description`**：为全部 68 个 Skill 撰写适配 **Hermes Desktop** 的中文详细触发描述（前 60 字突出核心定位与高频触发词，总长控制在 1024 字符以内，涵盖触发场景、CAS/监管规则、数据源与核心交付物）。
- **解耦与独立维护**：移除 `.hermes-skills-generated` 生成标记，与 `scripts/export-hermes-skills.py` 及旧的 60 字符硬限制解耦，防止后续导出误覆盖手工适配内容。
- **重名消歧（全局名称唯一）**：将 `fund-admin/` 下与 `china-finance/` 同名的 5 个技能统一重命名为 `china-fund-accrual-schedule`、`china-fund-break-trace`、`china-fund-gl-recon`、`china-fund-roll-forward`、`china-fund-variance-commentary`。
- **端到端工作流编排（`research/`）**：将原 4 个 Claude Agent 插件适配为编排型 Workflow Skills（`china-earnings-reviewer`、`china-market-researcher`、`china-model-builder`、`china-pitch-agent`），并新增基金全流程 `china-fund-reviewer`，支持按需 `skill_view` 与 `delegate_task` 串联底层技能及人工复核卡点。
- **保留原有数据与路由体系**：保留 Wind、iFind、AkShare、China News 的工具说明、数据源优先级与 **MCPHub Lite** 工具路由块，不自动注册 MCP，不修改 MCPHub，不自动安装到任何 Hermes profile。

## 目录结构（68 个 Skills）

| 目录 | 数量 | 说明 |
|---|---:|---|
| `research/` | 5 | 端到端编排型 Workflow Skills（业绩点评、行研、财务建模、投行 Pitch、基金核算归因） |
| `china-finance/` | 31 | A 股财报分析、三表/DCF/LBO/Comps 建模、晨会、Excel/PPT 等核心技能 |
| `fund-admin/` | 6 | 基金净值核算、应计、对账、持仓核查、结转与归因（含 5 个 `china-fund-*` 消歧技能） |
| `investment-banking/` | 10 | Pitch Deck、并购模型、CIM、Teaser、买方名单、数据包、交易跟踪 |
| `private-equity/` | 9 | 尽调清单、管理层访谈、IC Memo、IRR/MOIC、投后监控、价值提升计划 |
| `wealth-management/` | 5 | 客户报告、客户回访、家庭理财规划、投资建议书、组合再平衡 |
| `operations/` | 2 | 中国身份文件解析与 KYC/AML 合规规则 |

## 安装 Skills

将所需类别或单个 Skill 目录复制到目标 profile（例如 `mango`）的 `$HERMES_HOME/skills/`。例如：

```text
$HERMES_HOME/skills/research/china-earnings-reviewer/SKILL.md
$HERMES_HOME/skills/china-finance/china-market-data/SKILL.md
$HERMES_HOME/skills/fund-admin/china-fund-gl-recon/SKILL.md
```

> 若你的目标 profile 专注于投研、建模、并购与基金研究，可按需复制 `research/`、`china-finance/`、`fund-admin/`、`investment-banking/`、`private-equity/`（以及按需 `wealth-management/`），不放入 `operations/`（KYC/AML）。若之前曾安装过旧版 `fund-admin/`，请先删除旧目录再复制新目录，避免残留重名文件夹。

请在新会话中确认 Skills 已被发现。只有安装 Skills 不会让数据工具自动可用；需要实际取数时，仍须按照主 [README.md](../README.md) 配置对应 MCP 服务。本兼容层当前不执行该注册步骤。

## 重新导出与独立维护

`hermes/skills/` 已移除 `.hermes-skills-generated` 标记并转为独立维护，不再受 `scripts/export-hermes-skills.py` 覆盖。如需从 `vertical-plugins/` 另行导出副本到其他自定义目录，请在仓库根目录执行并显式指定 `--output`：

```bash
python -B scripts/export-hermes-skills.py --output /path/to/export-dir
```

由于 `hermes/skills/` 无生成标记，直接运行默认输出命令会触发安全保护并拒绝覆盖，避免手工适配内容被误删。

## 验证

```bash
python -B -m unittest tests.test_hermes_skill_export -v
python -B -m unittest discover -s tests -v
```

`tests/test_hermes_skill_export.py` 验证 68 个独立 Skills 的数量、YAML frontmatter 合法性、全局名称唯一性、`description` 长度（60 < len ≤ 1024）、`related_skills` 引用完整性及未标记目录防覆盖保护；上述验证不代表 MCP 注册或真实金融数据调用已完成。
