# 财报取数与复算 · Agent Skill

在你常用的 IDE 里打开中文年报、半年报或季报，直接向 AI 助手提问。这个 Skill 会找出计算需要的两笔金额，核对报表、期间和单位，再给出结果、算式和 PDF 页码。点开原文就能查数。

> **试着问**　帮我看这份年报。2024 年合并口径的经营现金流比净利润多还是少？差多少亿元？请标出两笔数在哪一页。

以 [古井贡酒 2024 年年报](https://static.cninfo.com.cn/finalpage/2025-04-28/1223320623.PDF) 为例，你会得到这样的回答。

**经营现金流比净利润少 9.79 亿元。** 两笔金额均为 2024 年全年合并口径，净利润包含少数股东损益。

| 科目 | 报表原数 | 位置 |
|---|---:|---|
| 经营活动产生的现金流量净额 | 4,727,652,873.85 元 | [合并现金流量表，第 75 页](https://static.cninfo.com.cn/finalpage/2025-04-28/1223320623.PDF#page=75) · `P075L024` |
| 净利润 | 5,706,611,578.81 元 | [合并利润表，第 72 页](https://static.cninfo.com.cn/finalpage/2025-04-28/1223320623.PDF#page=72) · `P072L004` |

（4,727,652,873.85 − 5,706,611,578.81）÷ 100,000,000 ≈ **−9.79 亿元**。

## 在你的 IDE 里使用

这是一个按 [Agent Skills 规范](https://agentskills.io/specification)组织的技能。支持该规范的助手可以直接读取 [SKILL.md](SKILL.md)。其他编辑器可以通过项目文件或 Python 终端使用。核心脚本不依赖特定 IDE 或模型厂商。

**最快的方式**　把这段话发给能读写项目文件并运行终端的 AI 助手。

> 请从 https://github.com/liudachuizzz/finreport-evidence-skill 获取财报取数与复算 Skill。按仓库 README 为当前 IDE 选一个项目级安装位置，保留已有安装。用项目的 Python 3.10+ 环境安装 PDF 依赖，并用自带示例检查合并资产负债率为 37.50%、母公司为 25.00%。如果没有技能入口，请直接读取 SKILL.md 执行。

### 手动安装

[下载仓库](https://github.com/liudachuizzz/finreport-evidence-skill/archive/refs/heads/main.zip)并解压，或用 Git 克隆。在仓库根目录打开终端，选下表中对应的一行。将 `--project` 后的路径改成你平时放财报的项目目录。安装脚本只复制技能所需的文件，已有同名目录时停止。

| 环境 | 安装参数 | 项目内的技能父目录 |
|---|---|---|
| [VS Code / GitHub Copilot](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference) | `--target copilot` | `.github/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `--target claude` | `.claude/skills/` |
| [Cursor](https://cursor.com/docs/context/skills) | `--target cursor` | `.cursor/skills/` |
| [Windsurf](https://docs.windsurf.com/windsurf/cascade/skills) | `--target windsurf` | `.windsurf/skills/` |
| [Codex](https://developers.openai.com/codex/skills/) 或读取 `.agents/skills` 的助手 | `--target agents` | `.agents/skills/` |
| 其他 IDE 或助手 | `--target manual` | `skills/`，手动指定文件 |

以 VS Code 的 Copilot 为例，建议在项目的 Python 虚拟环境中执行。

```shell
python install.py --target copilot --project "D:/我的财报项目"
python -m pip install -r requirements.txt
```

macOS 和 Linux 可用 `python3` 和本机路径。仅处理分页 JSON 时可跳过第二行。安装后回到目标项目，按需重新载入技能。无需在多个目录重复安装。也可运行 `python install.py --zip finreport-evidence-skill.zip` 生成便携包，解压后把整个 `finreport-evidence-skill` 文件夹放入对应父目录。

**没有自动识别技能时**，在对话中引用安装目录的 `SKILL.md`，例如手动安装后可以这样说。

> 请读取 skills/finreport-evidence-skill/SKILL.md，按其中的步骤用本地脚本分析我提供的年报，计算年末合并资产负债率，列出原数和出处。

**只有终端时**，在仓库或技能根目录运行这两条命令即可验证示例。普通 Python 模式需要自己核对表头、提供取数记录，不能自动进行自然语言问答。

```shell
python scripts/finreport.py retrieve --report examples/report.pages.json --question "请按合并口径计算2024年末资产负债率。" --repair C_DEBT --output evidence.json
python scripts/finreport.py verify --evidence evidence.json --task C_DEBT --answer examples/answer.json
```

## 可以直接问的六类问题

附上财报或给出本地文件路径。说明看合并报表还是母公司报表，以及要看哪个期间。下面以合并口径为例。

| 想了解 | 可以这样问 |
|---|---|
| 资产负债率 | 2025 年末，每 100 元资产对应多少元负债？ |
| 净利率 | 2025 年全年净利润占营业收入的百分比是多少？用含少数股东损益的净利润。 |
| 经营现金流与净利润的差额 | 上半年经营活动现金流量净额比净利润多了多少亿元？ |
| 经营现金流占营收比 | 前三季度累计经营现金流量净额占营业收入多少？ |
| 营业收入变化率 | 今年上半年营收比上年同期增长了百分之几？ |
| 经营现金流变化额 | 与上年同期相比，前三季度累计经营现金流量净额增加或减少了多少亿元？ |

没有财报也能试。安装后直接发送下面的问题。

> 用技能自带的 examples/report.pages.json，分别算 2024 年末合并口径和母公司口径的资产负债率，并列出各自的页码。

这是一份虚构样本。合并口径应得 **37.50%**，来自第 2 页。母公司口径应得 **25.00%**，来自第 1 页。[查看命令行示例和证据不足的情形](examples/README.md)

## 能少给模型读多少材料？

在两轮各 144 题的 DeepSeek API 测试中，按公式选行并补读（E）比输入财报全文（A）分别**节省 99.28% 和 99.22% 的输入 token**。全文组在两轮中直接答对的题都更多。经同一套引用核验和公式复算后，第一轮两组持平，第二轮全文组多答对 2 题。

| 实验 | 全文 A 复算正确率 | 本方法 E 复算正确率 | A → E 的总输入 token |
|---|---:|---:|---:|
| ABCDE · 原样本 | 100.00% | 100.00% | 25,759,602 → 186,022 |
| ACE · 新公司 | 100.00% | 98.61% | 24,702,636 → 193,553 |

第一轮还比较了传统混合检索 RAG（B）。同一模型、财报、题目和提示词下，E 比 B **少用 53.90% 的输入 token，复算正确率高 19.44 个百分点**。E 的开发参考了这一轮的错误。新公司实验未运行 B。不同方法选择的证据与实际 token 数不同。

[查看完整结果、相同字符上限对照和离线复核方法](references/results.md)

## 使用时需要注意什么

- **文件格式**　可读取带文字层的 PDF 和[分页 JSON](references/inputs.md)。如果报表页是扫描图片，需要先做文字识别并保留物理页码。引用的 PDF 页码从第 1 页开始，可能与印刷页码不同。
- **证据与口径**　Skill 默认检查公式所需的科目，遇到断行或缺项会补查原文。脚本检查引用行中有没有对应金额并执行计算。表头、列次和主体仍要结合原文判断。无法确认时会说明缺什么。
- **数据处理**　选行和复算脚本在本地运行，不自行请求模型 API。使用 AI 助手时，证据可能发送到所选模型服务，具体取决于你的 IDE 和模型配置。处理非公开报告前请确认使用环境符合你的数据要求。

[技能说明](SKILL.md) · [公式与输入格式](references/inputs.md) · [方法与测试数据](references/repair.md) · [ABCDE、ACE 和三模型对照结果](references/results.md) · [MIT 许可证](LICENSE)
