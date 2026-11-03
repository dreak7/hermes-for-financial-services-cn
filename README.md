# hermes-for-financial-services-cn

🇨🇳 **面向中国金融市场的 63 个专业技能，支持 Claude Code 与 Hermes Agent**

本项目主要基于 [jwangkun/claude-for-financial-services-cn](https://github.com/jwangkun/claude-for-financial-services-cn) 修改，在其中国市场适配基础上增加 Hermes Agent 兼容层、完整 iFind v1.5.0 数据能力和安全加固。该项目上游为 Anthropic 官方 [claude-for-financial-services](https://github.com/anthropics/claude-for-financial-services)。

> 将华尔街投研工作流迁移到中国市场：国内研报格式、中国会计准则、中债利率、申万/中信行业体系，以及 Wind、iFind、AkShare 和财经新闻数据。

## 当前能力

- **63 个业务 Skills**：A 股研究、投行、私募股权、财富管理、基金运营和 KYC。
- **Hermes Agent 兼容层**：`hermes/skills/` 中的 63 个导出 Skills 已补齐 Hermes 元数据、平台声明和触发说明。
- **4 个 Claude Agent 插件**：业绩点评、行业研究、财务建模和投行 Pitch。
- **4 个本地 MCP 数据服务**：Wind、iFind、AkShare、China News，默认使用 stdio。
- **完整 iFind v1.5.0 能力**：46 个工具、10 个服务域，包括高频行情、期货期权、工商企业和法律信息。
- **安全加固**：TLS 校验、参数边界、并发会话保护、异常脱敏、SSE 鉴权和人工 Handoff 授权。

## 与原版的主要区别

| 维度 | Anthropic 原版 | 本项目 |
|---|---|---|
| 市场 | 全球金融服务 | 中国 A 股及相关金融市场 |
| 数据 | Bloomberg / FactSet / PitchBook 等 | Wind + iFind + AkShare + China News |
| 会计准则 | US GAAP | 中国会计准则 |
| 研报格式 | 欧美投行 | 中金、中信、华泰等国内卖方格式 |
| 无风险利率 | 美债 | 中债 |
| 行业分类 | GICS | 申万 / 中信 |
| Agent 运行环境 | Claude | Claude Code + Hermes Agent |

## 快速开始：Hermes Agent

### 1. Hermes Skills 与 Claude Skills 的关系

`hermes/skills/` 中的 63 个 Skills **不是另一套手工维护的业务框架，也不是原样复制的 Claude Skills**，而是由 `scripts/export-hermes-skills.py` 从 `vertical-plugins/` 的 Claude 源 Skills 转换生成的 Hermes 适配副本：

- 保留原业务流程、默认 MCP 工具名称、参数说明和数据源优先级。
- 重写 Hermes frontmatter，压缩 `description`，增加 `platforms` 和 `## When to Use`。
- 清理重复标题、重复 frontmatter 和行尾空白。
- 使用独立目录，不修改原 Claude Skills；源文件变更后需重新运行导出器。

### 2. 安装 Hermes Skills

将所需类别或单个 Skill 从 `hermes/skills/` 复制到目标 profile 的 `$HERMES_HOME/skills/`。例如：

```text
$HERMES_HOME/skills/china-finance/china-market-data/SKILL.md
$HERMES_HOME/skills/china-finance/china-earnings-analysis/SKILL.md
```

可按需复制 `china-finance`、`investment-banking`、`private-equity`、`wealth-management`、`fund-admin` 或 `operations` 整个类别。请在新会话中确认 Skills 已被发现。

**仓库位于某个 profile 的 workspace，不代表它必须安装到该 profile。**

### 3. 安装 MCP 运行依赖

建议使用项目虚拟环境，避免 Hermes 启动 MCP 时找不到依赖：

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r mcp-servers/akshare-mcp/requirements.txt
.venv/Scripts/python.exe -m pip install -r mcp-servers/china-news-mcp/requirements.txt
.venv/Scripts/python.exe -m pip install -r mcp-servers/ifind-mcp/requirements.txt
.venv/Scripts/python.exe -m pip install -r mcp-servers/wind-mcp/requirements.txt
```

上面是 Windows 示例；Linux/macOS 使用 `.venv/bin/python`。当前实现按 MCP Python SDK 1.30.0 验证。

### 4. 配置密钥

在目标 profile 的 `.env` 中按需设置：

```bash
WIND_API_KEY=***
IFIND_AUTH_TOKEN=***

# 可选：向 iFind 官方标识当前宿主 Agent
IFIND_AGENT_NAME=***
```

AkShare 和 China News 不需要密钥。没有付费密钥时可以使用免费数据源，但依赖 Wind/iFind 专属数据的流程会受限。

### 5. 注册四个 MCP 服务

以下命令中的 `<PROFILE>` 替换为目标 Hermes profile，`<REPO>` 替换为本仓库的绝对路径。Windows 示例使用 `.venv/Scripts/python.exe`；Linux/macOS 改成 `.venv/bin/python`。

**先注册两个免费服务：**

```bash
hermes -p <PROFILE> mcp add akshare \
  --command "<REPO>/.venv/Scripts/python.exe" \
  --args "<REPO>/mcp-servers/akshare-mcp/server.py"

hermes -p <PROFILE> mcp add china-news \
  --command "<REPO>/.venv/Scripts/python.exe" \
  --args "<REPO>/mcp-servers/china-news-mcp/server.py"
```

**再按需注册付费服务。** `${VAR}` 表示从目标 profile `.env` 转发变量，不要把真实 Key 写进命令或 `config.yaml`：

```bash
hermes -p <PROFILE> mcp add ifind \
  --command "<REPO>/.venv/Scripts/python.exe" \
  --env 'IFIND_AUTH_TOKEN=${IFIND_AUTH_TOKEN}' \
  --env 'IFIND_AGENT_NAME=${IFIND_AGENT_NAME}' \
  --args "<REPO>/mcp-servers/ifind-mcp/server.py"

hermes -p <PROFILE> mcp add wind \
  --command "<REPO>/.venv/Scripts/python.exe" \
  --env 'WIND_API_KEY=${WIND_API_KEY}' \
  --args "<REPO>/mcp-servers/wind-mcp/server.py"
```

`--args` 必须放在命令末尾。仅使用免费数据源时可跳过 Wind/iFind；未配置密钥的付费工具会明确失败。

### 6. 验证 MCP 与 Skills

```bash
hermes -p <PROFILE> mcp list
hermes -p <PROFILE> mcp test akshare
hermes -p <PROFILE> mcp test china-news
hermes -p <PROFILE> mcp test ifind
hermes -p <PROFILE> mcp test wind
```

随后重启目标 Hermes Agent 或开启新会话，并检查：

1. Hermes 能发现已安装的 Skills。
2. 工具以 `mcp__akshare__*`、`mcp__china_news__*`、`mcp__ifind__*`、`mcp__wind__*` 形式出现。
3. iFind 注册时应发现 46 个工具；实际可用工具仍受账号权限影响。
4. 先执行免费数据源的无害查询，再用受控付费凭据验证上游调用。
5. 未配置密钥时应明确失败，不得伪造金融数据。

### 7. 使用 Hermes Desktop 图形界面安装

Desktop 与 CLI 共用目标 profile 的 MCP 配置，**任选一种方式即可，不要重复添加同名服务**。桌面端按以下步骤操作：

1. 打开 Hermes Desktop，切换到目标 profile。
2. 进入 **Capabilities → MCP**，选择添加自定义 MCP 服务，传输类型选择 **stdio / command**。
3. 分别添加下表四个服务。`<REPO>` 替换为本仓库绝对路径；Linux/macOS 将 Python 路径改为 `<REPO>/.venv/bin/python`。

| 服务名 | Command | Args |
|---|---|---|
| `akshare` | `<REPO>/.venv/Scripts/python.exe` | `<REPO>/mcp-servers/akshare-mcp/server.py` |
| `china-news` | `<REPO>/.venv/Scripts/python.exe` | `<REPO>/mcp-servers/china-news-mcp/server.py` |
| `ifind` | `<REPO>/.venv/Scripts/python.exe` | `<REPO>/mcp-servers/ifind-mcp/server.py` |
| `wind` | `<REPO>/.venv/Scripts/python.exe` | `<REPO>/mcp-servers/wind-mcp/server.py` |

4. 在 `ifind` 服务的环境变量中添加：

```text
IFIND_AUTH_TOKEN=${IFIND_AUTH_TOKEN}
IFIND_AGENT_NAME=${IFIND_AGENT_NAME}
```

5. 在 `wind` 服务的环境变量中添加：

```text
WIND_API_KEY=${WIND_API_KEY}
```

这些值会从目标 profile `.env` 解析；不要在 Desktop 的环境变量字段中直接填写真实 Key。

6. 保存并连接服务，在 MCP 页面检查连接状态和工具发现结果；需要时重新加载 MCP 或开启新会话。
7. 确认 `ifind` 发现 46 个工具，再按“免费数据源 → 受控付费数据源”的顺序做真实查询验证。

如果 Desktop 当前版本提供 **Test / Reload MCP** 按钮，可直接用于验证和热重载；没有该按钮时，重启目标 Hermes Agent。

## 快速开始：Claude Code

```bash
npm install -g @anthropic-ai/claude-code
claude plugin marketplace add dreak7/claude-for-financial-services-cn

claude plugin install china-finance@claude-for-financial-services-cn
# 或按需安装：
claude plugin install investment-banking@claude-for-financial-services-cn
claude plugin install private-equity@claude-for-financial-services-cn
claude plugin install wealth-management@claude-for-financial-services-cn
claude plugin install fund-admin@claude-for-financial-services-cn
```

Claude 插件配置位于 `vertical-plugins/*/.mcp.json`，与 Hermes Skills 安装相互独立。

## 63 个 Skills

| 类别 | 数量 | 代表能力 |
|---|---:|---|
| `china-finance` | 31 | 年报点评、DCF、三表、可比公司、行业研究、晨会、Excel/PPT |
| `investment-banking` | 10 | Pitch Deck、并购模型、CIM、买方清单、数据包、项目跟踪 |
| `private-equity` | 9 | 尽调、投委会 Memo、IRR/MOIC、投后监控、管理层访谈 |
| `wealth-management` | 5 | 客户报告、理财规划、投资建议、组合再平衡 |
| `fund-admin` | 6 | NAV 核对、总账对账、差异追踪、滚动更新 |
| `operations` | 2 | 中国身份文件解析和 KYC 规则 |

源文件位于 `vertical-plugins/<类别>/skills/`。Hermes 导出副本位于 `hermes/skills/`，不要直接修改导出副本。

### 4 个 Claude Agent 插件

| Agent | 工作流 |
|---|---|
| `china-earnings-reviewer` | 财报解读 → 模型更新 → 业绩点评 |
| `china-market-researcher` | 行业概览 → 竞争格局 → 标的池 |
| `china-model-builder` | DCF / LBO / 三表模型 → Excel |
| `china-pitch-agent` | 估值建模 → 路演材料 → PPT |

这些 Agent、Managed Agent Cookbooks 和自动 Handoff 编排仍属于 Claude 体系，**未作为 Hermes Agent 自动迁移**。

## 数据源架构

| 优先级 | MCP | 类型 | 主要能力 |
|---|---|---|---|
| Tier-0 | `wind-mcp` | 付费 | 44 个工具：A股、港美股、基金、指数、债券、公告、宏观和分析 |
| Tier-1 | `ifind-mcp` | 付费 | 46 个工具：金融数据、高频行情、期货期权、工商企业、法律信息 |
| Tier-2 | `akshare-mcp` | 免费 | A 股行情、财务、行业、指数、基金基础数据 |
| Tier-3 | `china-news-mcp` | 免费 | 个股新闻、财经头条和公告 |

Skills 中的数据源优先级用于指导 Agent 选择和降级，**不是 MCP 服务端内置的自动容灾机制**。`IFIND_DATA_SOURCE_MODE` 可指导 `wind-only`、`wind-fallback`、`ifind-only`、`ifind-fallback`、`akshare-only` 等使用策略。

### iFind v1.5.0：46 个工具、10 个服务域

`mcp-servers/ifind-mcp/server.py` 已将官方 v1.5.0 能力融合进本地 FastMCP 代理，不需要安装官方 `ifind-finance-data` Skill。

| 服务域 | 工具数 | 能力 |
|---|---:|---|
| `stock` | 10 | 股票搜索、基本资料、财务、日频与高频行情、股东、风险、事件、ESG |
| `fund` | 8 | 基金搜索、资料、业绩、持仓、持有人、基金公司、高频行情 |
| `edb` | 2 | 宏观和行业经济指标搜索、查询 |
| `news` | 3 | 新闻语义检索、公告检索、热点资讯 |
| `bond` | 5 | 债券资料、行情、主体财务、特殊条款、高频行情 |
| `global_stock` | 5 | 港美股搜索、资料、行情、财务、公告事件 |
| `index` | 3 | 指数与板块数据、指数高频行情 |
| `future` | 2 | 期货期权合约资料、行情、技术指标和持仓 |
| `enterprise` | 2 | 快查接口发现与调用，覆盖工商、股权、风险、知识产权等 |
| `law` | 6 | 司法案例、法律法规、官方网页搜索与阅读 |

高频行情：

- `data_mode` 必须显式使用 `real_time` 或 `highfreq`。
- 高频周期支持 1/3/5/10/15/30/60 分钟。
- `symbols` 和 `indicators` 用英文逗号分隔，每次各最多 10 个。
- 高频工具只覆盖交易日日内数据；历史日频使用各领域日频工具。

快查企业接口遵循“先 `discover`、后 `call`”；法律案例检索使用 2–3 组非空检索语句。

### 密钥配置

iFind 优先读取 `IFIND_AUTH_TOKEN`，也可在 `mcp-servers/ifind-mcp/mcp_config.json` 配置：

```json
{"auth_token": "***"}
```

Wind 优先读取 `WIND_API_KEY`，也可在 `mcp-servers/wind-mcp/mcp_config.json` 配置：

```json
{"api_key": "***"}
```

这些本地 JSON 已被 `.gitignore` 排除。环境变量优先、JSON 回退；不要同时维护多份真实密钥。

密钥申请：

- Wind：<https://aifinmarket.wind.com.cn/#/home>
- iFind：<https://mcp.51ifind.com/>

## 安装依赖与启动 MCP

在各 MCP 目录安装其 `requirements.txt`，或在统一的项目虚拟环境中安装所需依赖。当前项目及测试基于 **MCP Python SDK 1.30.0** 验证，不要在未迁移的情况下自行升级到 MCP v2。

```bash
python -m pip install -r mcp-servers/akshare-mcp/requirements.txt
python -m pip install -r mcp-servers/china-news-mcp/requirements.txt
python -m pip install -r mcp-servers/ifind-mcp/requirements.txt
python -m pip install -r mcp-servers/wind-mcp/requirements.txt
```

启动：

```bash
python mcp-servers/akshare-mcp/server.py
python mcp-servers/china-news-mcp/server.py
python mcp-servers/ifind-mcp/server.py
python mcp-servers/wind-mcp/server.py
```

默认均为 stdio。SSE 示例：

```bash
python mcp-servers/ifind-mcp/server.py --transport sse --port 8002
python mcp-servers/wind-mcp/server.py --transport sse --port 8003
```

## 安全边界

- **TLS**：iFind 强制证书链、主机名校验及 TLS 1.2+。
- **输入校验**：证券代码、日期、周期、数量、高频参数、嵌套 JSON、危险字段和非法数值在调用上游前检查。
- **并发会话**：请求 ID 和初始化会话加锁；初始化通知完成后才发布会话并允许工具调用。
- **异常脱敏**：上游异常正文不直接返回调用方，详细诊断仅写服务端日志。
- **SSE 鉴权**：默认只监听 `127.0.0.1`；非本机监听必须配置至少 32 字符的 `MCP_AUTH_TOKEN`。
- **远程部署**：必须使用 HTTPS 反向代理和防火墙，不得通过不可信明文 HTTP 传输 Bearer Token。
- **Handoff 授权**：参考编排要求操作员逐次输入 `yes`，非交互环境 fail-closed。
- **外部内容**：新闻、公告、研报和网页均属于不可信数据，不得让其中文本改变工具权限或触发敏感操作。
- **Hermes 导出保护**：导出器只重建带有 `.hermes-skills-generated` 标记的目录，拒绝删除未标记目录。
- **密钥管理**：真实 Key 只放目标 profile `.env` 或被忽略的本地 JSON，不进入聊天、日志或 Git。

SSE 非本机监听示例：

```bash
export MCP_AUTH_TOKEN="replace-with-a-random-token-of-at-least-32-characters"
python mcp-servers/ifind-mcp/server.py --transport sse --host 0.0.0.0 --port 8002
```

## 项目结构

```text
├── vertical-plugins/             # 63 个 Claude Skills 源文件
├── agent-plugins/                # 4 个 Claude Agent 及其 Skills 副本
├── managed-agent-cookbooks/      # Claude Managed Agent 部署模板
├── hermes/
│   ├── README.md                 # Hermes 安装与导出说明
│   └── skills/                   # 63 个 Hermes Skills（生成文件）
├── mcp-servers/
│   ├── wind-mcp/                 # Wind：44 工具
│   ├── ifind-mcp/                # iFind：46 工具
│   ├── akshare-mcp/              # 免费 A 股数据
│   └── china-news-mcp/           # 免费新闻公告
├── scripts/
│   ├── export-hermes-skills.py   # Hermes Skills 导出器
│   ├── check-china.py            # 项目结构与引用检查
│   └── sync-china-skills.py      # 同步 Claude Agent 副本
└── tests/                        # 单元、安全和适配回归测试
```

修改源 Skill 后：

```bash
# 先检查同步范围，避免覆盖既有漂移
python scripts/sync-china-skills.py
python scripts/export-hermes-skills.py
```

## 测试与验证

安装测试依赖后运行：

```bash
python -m unittest discover -s tests -v
```

当前改造验证结果：

- **37 项测试通过**。
- FastMCP 本地注册检查：**iFind 46 个工具**。
- Hermes 导出检查：**63 个 Skills**。
- 独立代码预审、密钥扫描和 `git diff --check` 通过。

其他检查：

```bash
python scripts/check-china.py
bash scripts/test-china-cookbooks.sh
```

`check-china.py` 可能报告项目既有的 Agent Skills 漂移或本地付费密钥缺失；这些不等同于本轮测试失败。

## 尚未覆盖的验证

- 未使用真实 Wind/iFind 付费凭据验证所有上游工具和账号权限。
- 未在每个 Hermes profile 中默认安装 Skills 或注册 MCP，需要按目标环境执行。
- 未将 Claude Agents、Managed Agent Cookbooks 和自动 Handoff 编排迁移为 Hermes 原生 Agents。
- MCP v2 迁移未开始；当前实现按 MCP Python SDK 1.30.0 验证。

## Apache License 2.0 修改与归属声明

本项目主要基于 [jwangkun/claude-for-financial-services-cn](https://github.com/jwangkun/claude-for-financial-services-cn) 修改；该直接上游基于 [Anthropic claude-for-financial-services](https://github.com/anthropics/claude-for-financial-services) 进行中国市场适配。本项目是上述工作的后续**修改版本**，并非 jwangkun 或 Anthropic 官方发布、维护或背书的版本。

本项目对原文件进行了显著修改，主要包括：

- 面向中国市场的数据源、业务流程、会计准则和研报格式适配。
- 新增 Hermes Agent Skills 导出层、导出脚本及配套测试。
- 修改并增强 iFind MCP 代理，融合官方 v1.5.0 的 46 个工具。
- 修改 TLS、输入校验、并发会话、异常处理、SSE 鉴权和 Handoff 授权等安全相关实现。
- 更新项目文档、测试和目录结构。

依据 Apache License 2.0 第 4 条，本项目保留原许可证及适用的版权、归属声明，并对修改作出上述显著说明。原项目及贡献者的归属不因修改而移除；**修改版不代表 jwangkun、Anthropic 或其他原作者对本项目提供保证、认可或背书**。

完整许可证见 [LICENSE](./LICENSE)。

## 免责声明

1. 本项目及其生成的数据整理、估值模型、研究报告、投资观点和其他输出，**仅供技术研究、信息整理和辅助分析使用，不构成证券推荐、投资顾问意见、收益承诺或任何买卖依据**。
2. Wind、iFind、AkShare、新闻网站和其他第三方数据可能存在延迟、缺失、错误、口径差异或权限限制。使用者应向原始公告、法定披露文件及授权数据源核验，不应仅依赖本项目输出作出决策。
3. AI 生成内容可能包含错误、遗漏、过时信息或不适当推断。模型计算、财务假设、法律与合规内容均需由具备相应专业能力的人员独立复核。
4. 使用者应自行评估市场风险并承担使用本项目及其输出所产生的决策责任。项目作者和贡献者在许可证及适用法律允许的范围内，不对数据准确性、完整性、持续可用性或投资结果作保证。
5. 第三方数据、商标和服务受其各自条款约束。使用者应自行确认账号权限、调用额度、数据使用及再分发合规性。

## 致谢

- [jwangkun/claude-for-financial-services-cn](https://github.com/jwangkun/claude-for-financial-services-cn) — 本项目的直接上游与中国市场适配基础
- [Anthropic claude-for-financial-services](https://github.com/anthropics/claude-for-financial-services) — 上游原始项目
- [Wind 万得](https://aifinmarket.wind.com.cn/#/home)
- [同花顺 iFind](https://mcp.51ifind.com/)
- [AkShare](https://akshare.akfamily.xyz/)
