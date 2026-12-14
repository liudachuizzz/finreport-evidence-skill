# 财报取数与复算 · Codex Skill

把中文年报、半年报或季报交给 Codex，直接问财务指标。这个 Skill 会找出计算需要的两笔金额，核对报表、期间和单位，再给出结果、算式和 PDF 页码。点开原文就能查数。

> **试着问**　$finreport-evidence-skill 帮我看这份年报。2024 年合并口径的经营现金流比净利润多还是少？差多少亿元？请标出两笔数在哪一页。

以 [古井贡酒 2024 年年报](https://static.cninfo.com.cn/finalpage/2025-04-28/1223320623.PDF) 为例，你会得到这样的回答。

**经营现金流比净利润少 9.79 亿元。** 两笔金额均为 2024 年全年合并口径，净利润包含少数股东损益。

| 科目 | 报表原数 | 位置 |
|---|---:|---|
| 经营活动产生的现金流量净额 | 4,727,652,873.85 元 | [合并现金流量表，第 75 页](https://static.cninfo.com.cn/finalpage/2025-04-28/1223320623.PDF#page=75) · `P075L024` |
| 净利润 | 5,706,611,578.81 元 | [合并利润表，第 72 页](https://static.cninfo.com.cn/finalpage/2025-04-28/1223320623.PDF#page=72) · `P072L004` |

（4,727,652,873.85 − 5,706,611,578.81）÷ 100,000,000 ≈ **−9.79 亿元**。

## 安装到 Codex

在准备分析财报的项目里，把下面这句话发给 Codex。

> 请从 https://github.com/liudachuizzz/finreport-evidence-skill 安装财报取数与复算 Skill 到当前项目的 `.agents/skills/finreport-evidence-skill/`。检查 Python 3.10 或更新版本，在项目的虚拟环境中安装该目录下 requirements.txt 的 PDF 依赖，然后用自带的示例验证合并资产负债率是否为 37.50%。

<details>
<summary>也可以手动安装</summary>

在项目根目录执行，建议使用虚拟环境。

```shell
git clone https://github.com/liudachuizzz/finreport-evidence-skill.git .agents/skills/finreport-evidence-skill
python -m pip install -r .agents/skills/finreport-evidence-skill/requirements.txt
```

也可[下载 ZIP](https://github.com/liudachuizzz/finreport-evidence-skill/archive/refs/heads/main.zip)，解压后将含有 `SKILL.md` 的文件夹改名为 `finreport-evidence-skill`，放入项目的 `.agents/skills/`。PDF 需要安装上述依赖。仅使用分页 JSON 时，Python 标准库就够了。

</details>

回到项目，在 Codex 中输入 `$finreport-evidence-skill` 选择技能。如果暂时看不到，重启 Codex 后再试。[Codex 技能目录说明](https://developers.openai.com/codex/skills/)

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

> $finreport-evidence-skill 用技能自带的 examples/report.pages.json，分别算 2024 年末合并口径和母公司口径的资产负债率，并列出各自的页码。

这是一份虚构样本。合并口径应得 **37.50%**，来自第 2 页。母公司口径应得 **25.00%**，来自第 1 页。[查看命令行示例和证据不足的情形](examples/README.md)

## 使用时需要注意什么

- **文件格式**　可读取带文字层的 PDF 和[分页 JSON](references/inputs.md)。如果报表页是扫描图片，需要先做文字识别并保留物理页码。引用的 PDF 页码从第 1 页开始，可能与印刷页码不同。
- **证据与口径**　Skill 默认检查公式所需的科目，遇到断行或缺项会补查原文。脚本检查引用行中有没有对应金额并执行计算。表头、列次和主体仍要结合原文判断。无法确认时会说明缺什么。
- **数据处理**　选行和复算脚本在本地运行，不自行请求模型 API。使用 Codex 阅读材料时，相关内容会进入当前会话。处理非公开报告前请确认使用环境符合你的数据要求。

[技能说明](SKILL.md) · [公式与输入格式](references/inputs.md) · [方法与测试数据](references/repair.md) · [早期对照实验](references/results.md) · [MIT 许可证](LICENSE)
