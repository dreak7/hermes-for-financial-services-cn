# Hermes Agent 兼容层

本目录包含从 `vertical-plugins/` 导出的 63 个 Hermes Skills。原始 Claude 插件、四个 MCP 服务及默认数据接口均未修改。

## 适配范围

- 保留 Wind、iFind、AkShare、China News 的工具名称、参数说明和数据源优先级。
- 将 Skill frontmatter 转换为 Hermes 可加载格式，并补充 `## When to Use`。
- 保留各 Skill 的正文及附属资源。
- 不注册 MCP，不修改 MCPHub，不安装到任何 Hermes profile。

## 安装 Skills

将所需类别或单个 Skill 目录复制到目标 profile 的 `$HERMES_HOME/skills/`。例如，复制 `hermes/skills/china-finance/` 后，目录应类似：

```text
$HERMES_HOME/skills/china-finance/china-market-data/SKILL.md
$HERMES_HOME/skills/china-finance/china-earnings-analysis/SKILL.md
```

请在新会话中确认 Skills 已被发现。只有安装 Skills 不会让数据工具自动可用；需要实际取数时，仍须按照各 Skill 的默认说明配置对应 MCP 服务。本兼容层当前不执行该注册步骤。

## 重新导出

修改 `vertical-plugins/` 中的源 Skill 后，在仓库根目录通过 `terminal` 执行：

```bash
python -B scripts/export-hermes-skills.py
```

该命令只重建生成的 `hermes/skills/` 目录。请直接修改源 Skill，不要手工维护导出副本。

## 验证

```bash
python -B -m unittest tests.test_hermes_skill_export -v
python -B -m unittest discover -s tests -v
```

上述验证覆盖导出数量、Hermes 元数据和默认数据接口保留情况，不代表 MCP 注册或真实金融数据调用已完成。
