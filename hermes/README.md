# Hermes Agent 兼容层

本目录包含面向 **Hermes Desktop / Hermes Agent** 独立维护的 **68 个 Hermes Skills**：`hermes/skills/research/` 下收口了全部 66 个研究分析与编排技能（5 个端到端 Workflow Skills 与 5 大分析业务线子目录），`hermes/skills/operations/` 包含 2 个 KYC/AML 技能。原始 Claude 插件、四个 MCP 服务及默认数据接口均未修改。

## 适配范围

- **详细中文 `description`**：全部 68 个 Skill 均配备面向 **Hermes Desktop** 的中文触发描述（前 60 字突出定位与高频触发词，总长 ≤ 1024 字符，覆盖触发场景、CAS/监管规则、数据源与核心交付物）。
- **独立维护与防覆盖保护**：已移除 `.hermes-skills-generated` 标记并与 `scripts/export-hermes-skills.py` 解耦，避免后续导出误覆盖手工适配内容。
- **全局命名唯一**：`fund-admin/` 下原有的 5 个重名技能已统一命名为 `china-fund-accrual-schedule`、`china-fund-break-trace`、`china-fund-gl-recon`、`china-fund-roll-forward`、`china-fund-variance-commentary`，全部技能放入同一 profile 时不会发生命名冲突。
- **端到端工作流编排（`research/`）**：包含由 4 个 Claude Agent 插件适配而来的编排型 Workflow Skills（`china-earnings-reviewer`、`china-market-researcher`、`china-model-builder`、`china-pitch-agent`）以及基金全流程工作流 `china-fund-reviewer`，支持按需通过 `skill_view` 与 `delegate_task` 串联底层技能并保留人工复核卡点。
- **保留原有数据与路由体系**：保留 Wind、iFind、AkShare、China News 的工具说明、数据源优先级与 **MCPHub Lite** 工具路由块，不自动注册 MCP，不修改 MCPHub，不自动安装到任何 Hermes profile。

## 目录结构（68 个 Skills）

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

面向投研与金融分析的 Hermes profile 安装时，只需将 `hermes/skills/research/` **整目录复制**到目标 profile 的 `$HERMES_HOME/skills/research/`（如不需要财富管理模块，复制后可按需移除 `research/wealth-management/`；如需 KYC/AML 能力，可额外复制 `operations/`）：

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

> 请使用实体文件夹复制（不要使用软链接/symlink，以免递归扫描时被跳过）。若目标 profile 中此前安装过旧版平行目录，请先清理旧目录再复制新目录，避免残留重名文件夹。

请在新会话中确认 Skills 已被发现。只有安装 Skills 不会让数据工具自动可用；需要实际取数时，仍须按照主 [README.md](../README.md) 配置对应 MCP 服务。本兼容层当前不执行该注册步骤。

## 重新导出与独立维护

`hermes/skills/` 已移除 `.hermes-skills-generated` 标记并独立维护，不再受 `scripts/export-hermes-skills.py` 覆盖。如需从 `vertical-plugins/` 另行导出副本到其他自定义目录，请在仓库根目录执行并显式指定 `--output`：

```bash
python -B scripts/export-hermes-skills.py --output /path/to/export-dir
```

由于 `hermes/skills/` 无生成标记，直接运行默认输出命令会触发安全保护并拒绝覆盖。

## 验证

```bash
python -B -m unittest tests.test_hermes_skill_export -v
python -B -m unittest discover -s tests -v
```

`tests/test_hermes_skill_export.py` 递归校验全部 68 个独立 Skills（`research/` 66 个 + `operations/` 2 个）的数量、YAML frontmatter 合法性、全局名称唯一性、`description` 长度（60 < len ≤ 1024）、`related_skills` 引用完整性及未标记目录防覆盖保护；上述验证不代表 MCP 注册或真实金融数据调用已完成。
