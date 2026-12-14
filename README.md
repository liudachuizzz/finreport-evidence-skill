# 中文财报数值问答 · 报表科目选行法

给定一份财报和一个需要计算的指标，这个工具按公式寻找所需的两笔金额，把金额行、表头、单位和物理页码一起交给读者或模型，再核对引用、换算单位并执行公式。它来自研究项目《面向长篇财报数值问答的操作数证据对齐与可追溯校验方法研究》。

**评委可以从一个真实问题开始。** 古井贡酒 2024 年的经营现金流减去净利润是多少？两笔数分列在年报第 75 页和第 72 页。选行法找到了这两处，程序复算得 **−9.79 亿元**。另一个案例展示了为什么模型即使报对数字，程序仍会拒绝给出结果。[逐行查看两个案例](references/cases.md)

方法先用公式拆出“经营现金流量净额”和“净利润”两个科目，分别查找合并现金流量表和合并利润表。命中科目行后，程序补入表头、单位和上下文，让答题者可以区分本年与上年、合并与母公司。最终的每笔操作数都要能指回一行直接载有该金额的原文。

## 新增方法 E · 按公式检查缺项并补读

同一道题需要营业收入和经营现金流。初筛只找到了收入，现金流的科目名被金额隔成了两段。E 会在模型答题前检查公式需要的各项证据，回到原文补入漏掉的行。原方法 C 保持默认行为，启用 E 时给 `retrieve` 加上 `--repair 任务代码`。

```shell
python scripts/finreport.py retrieve --report examples/wrapped.pages.json --question "合并口径，2025年经营活动产生的现金流量净额占营业收入的百分比？" --repair CFO_REVENUE --output evidence.json
```

在 24 家新公司的 144 道同类题中，E 在 12 题补入原文，核验复算后答对 142 题，C 答对 137 题，全文答对 144 题。E 比全文少用 99.22% 的输入 token。[断行示例、对照实验与适用范围](references/repair.md) · [新公司逐题结果](references/ace-results.csv) · [补读代码](scripts/repair_selection.py)

## 运行第一个示例

准备 Python 3.10 或更新版本。在终端运行以下命令。示例使用虚构的三页财报，只需 Python 标准库，无需模型账号。

```shell
git clone https://github.com/liudachuizzz/finreport-evidence-skill.git
cd finreport-evidence-skill
python scripts/finreport.py retrieve --report examples/report.pages.json --question "请按合并口径计算2024年末资产负债率。" --output evidence.json
python scripts/finreport.py verify --evidence evidence.json --task C_DEBT --answer examples/answer.json
```

打开 `evidence.json` 可见合并资产负债表中的 6 行。负债合计 4,500.00 万元（`P002L005`），资产总计 12,000.00 万元（`P002L004`）。第二条 Python 命令读取示例答卷，检查这两笔数是否出现在引用行，最后输出 `"answer": "37.50"` 和 `"unit": "%"`。[查看证据不足时的示例](examples/README.md)

## 换成自己的财报

1. 准备带文字层的 PDF，或保留物理页码和换行的 [分页 JSON](examples/report.pages.json)。PDF 读取使用实验版本的 PyMuPDF，先运行 `python -m pip install -r requirements.txt`。扫描件可以先做 OCR，再提供分页文本。
2. 在问题中写明**会计主体、期间和算式**。下面的例子使用合并净利润和营业收入。任务代码、操作数名和单位见[六种指标与输入格式](references/inputs.md)。
3. 运行选行命令，再生成答题消息。将消息交给自己选用的模型，或由人工按证据填写答卷，保存为 `my-answer.json`。三个命令都在本地执行。

```shell
python scripts/finreport.py retrieve --report "年报.pdf" --question "合并口径，计算2024年度净利润占营业收入的百分比。" --output evidence.json
python scripts/finreport.py prompt --evidence evidence.json --task NET_MARGIN --output messages.json
python scripts/finreport.py verify --evidence evidence.json --task NET_MARGIN --answer my-answer.json
```

`verify` 会检查金额是否出现在所引原行，并按填报单位换算和复算。期间、列次、主体和金额单位在原文中是否对应，仍需读者或模型读表确认。若原文不足以确认其中一项，答卷应填 `insufficient`。[答卷字段与核验范围](references/inputs.md)

## 作为 Codex Skill 使用

在希望使用该方法的项目目录执行以下命令，或将下载的仓库完整放在该项目的 `.agents/skills/finreport-evidence-skill/` 下。[Codex 本地 Skill 目录说明](https://learn.chatgpt.com/docs/build-skills)

```shell
git clone https://github.com/liudachuizzz/finreport-evidence-skill.git .agents/skills/finreport-evidence-skill
```

在该项目的 Codex 对话中输入：

> 使用 $finreport-evidence-skill，从我提供的年报计算 2024 年末合并资产负债率。请列出两个原数、单位、列标题和 PDF 物理页码，再按公式复算。

## 研究结果与复现

24 家此前未参与开发的非金融公司，每家 6 道合并口径题。预设的 DeepSeek 主比较中，混合检索基线答对 **116/144**，报表科目选行法答对 **130/144**。同题比较有 21 题由错转对，7 题由对转错，净增 **9.72 个百分点**。按公司配对的 95% 区间为 **1.39 至 17.36** 个百分点。智谱和 GPT 的点估计相同，GPT 的区间包含零。[查看三模型结果、计分定义和局限](references/results.md)

- **复算成绩。** 在仓库根目录运行 `python references/recount.py`，从 864 条记录里的程序答案、单位和认可参考重新计分。[逐题记录](references/core-results.csv)
- **复现证据选择。** 从财报清单下载原件，按报告编号重跑该公司的六道题，逐题核对选中证据的指纹。[财报原件与 SHA-256](references/reports.csv) · [原始题面](references/questions.csv) · [复现步骤](references/cases.md)
- **阅读实现。** 规则由公式和科目确定目标报表，选取金额行及邻近表头，再按 2,048 个源字符的默认预算保留原文。[科目与报表规则](scripts/statement_rules.py) · [选行与检索回退](scripts/scope_retrieval.py) · [引文核验与六种公式](scripts/answer_guard.py)

团队代码采用 [MIT 许可证](LICENSE)。财报原件由各上市公司披露，下载地址指向巨潮资讯。
