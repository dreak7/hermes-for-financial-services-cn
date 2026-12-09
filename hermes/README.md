# Hermes Agent 兼容层

本目录包含面向 **Hermes Desktop / Hermes Agent** 独立维护的 **68 个 Hermes Skills**，已按**方案 B**完成物理目录结构重排：`hermes/skills/research/` 统一收口全部 66 个研究分析与编排技能（5 个端到端 Workflow Skills + 5 大分析业务线子目录），`hermes/skills/operations/` 保留 2 个 KYC/AML 技能。原始 Claude 插件、四个 MCP 服务及默认数据接口均未修改。

## 适配范围

- **全面重写 `description`**：为全部 68 个 Skill 撰写适配 **Hermes Desktop** 的中文详细触发描述（前 60 字突出核心定位与高频触发词，总长控制在 1024 字符以内，涵盖触发场景、CAS/监管规则、数据源与核心交付物）。
- **解耦与独立维护**：移除 `.hermes-skills-generated` 生成标记，与 `scripts/export-hermes-skills.py` 及旧的 60 字符硬限制解耦，防止后续导出误覆盖手工适配内容。
- **重名消歧（全局名称唯一）**：将 `fund-admin/` 下与 `china-finance/` 同名的 5 个技能统一重命名为 `china-fund-accrual-schedule`、`china-fund-break-trace`、`china-fund-gl-recon`、`china-fund-roll-forward`、`china-fund-variance-commentary`。
- **端到端工作流编排（`research/`）**：将原 4 个 Claude Agent 插件适配为编排型 Workflow Skills（`china-earnings-reviewer`、`china-market-researcher`、`china-model-builder`、`china-pitch-agent`），并新增基金全流程 `china-fund-reviewer`，支持按需 `skill_view` 与 `delegate_task` 串联底层技能及人工复核卡点。
- **保留原有数据与路由体系**：保留 Wind、iFind、AkShare、China News 的工具说明、数据源优先级与 **MCPHub Lite** 工具路由块，不自动注册 MCP，不修改 MCPHub，不自动安装到任何 Hermes profile。

## 目录结构（68 个 Skills，方案 B）

```text
hermes/skills/
├── research/                               # 共 66 个（5 个总控工作流 + 61 个分析技能）
│   ├── china-earnings-reviewer/SKILL.md    # 业绩点评工作流
│   ├── china-market-researcher/SKILL.md    # 行业研究工作流
│   ├── china-model-builder/SKILL.md        # 财务建模工作流
│   ├── china-pitch-agent/SKILL.md          # 投行 Pitch 工作流
│   ├── china-fund-reviewer/SKILL.md        # 基金核算归因工作流
│   ├── china-finance/                      # 31 个 A股投研与财务建模基础技能
│   ├── fund-admin/                         # 6 个基金核算与归因技能（含 5 个 china-fund-*）
│   ├── investment-banking/                 # 10 个投行并购与材料技能
│   ├── private-equity/                     # 9 个 PE 尽调与投后技能
│   └── wealth-management/                  # 5 个财富管理技能
└── operations/                             # 共 2 个（中国身份文件解析与 KYC/AML 规则）
```

## 安装 Skills

由于仓库 `hermes/skills/` 本身已按**方案 B** 整理完毕，面向投研专属 profile（例如 `mango`）安装时，只需**直接复制整个 `hermes/skills/research/` 目录**到 `$HERMES_HOME/skills/research/` 即可（如不需要财富管理，可在复制后删去 `research/wealth-management/`；如需 KYC/AML 能力，再额外复制 `operations/`）：

```text
$HERMES_HOME/skills/
└── research/
    ├── china-earnings-reviewer/SKILL.md
    ├── ...
    ├── china-finance/china-market-data/SKILL.md
    ├── fund-admin/china-fund-gl-recon/SKILL.md
    ├── investment-banking/...
    ├── private-equity/...
    └── wealth-management/...
```

> 请使用实体文件夹复制（勿在 `skills/research/` 中使用软链接/symlink，以免 Windows/Python 环境下被递归扫描跳过）。若之前曾安装过旧版平行目录，请先清理目标 profile `skills/` 下的旧目录再复制。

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

`tests/test_hermes_skill_export.py` 递归校验全部 68 个独立 Skills（`research/` 66 个 + `operations/` 2 个）的数量、YAML frontmatter 合法性、全局名称唯一性、`description` 长度（60 < len ≤ 1024）、`related_skills` 引用完整性及未标记目录防覆盖保护；上述验证不代表 MCP 注册或真实金融数据调用已完成。
