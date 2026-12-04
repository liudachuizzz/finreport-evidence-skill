# 两份年报里的证据与计算

下面两题均来自 24 家新公司的主检验。每题在同一个 DeepSeek 模型下比较混合检索基线和报表科目选行法，原文预算均为 2,048 字符。页码按 PDF 物理页计，行号来自实验固定版本的分页文本。

## 古井贡酒：两笔原数分列在两张报表

**问题**　2024 年度合并口径的经营活动现金流量净额，减去包括少数股东损益在内的净利润，差额是多少亿元？

- 合并现金流量表第 75 页 `P075L024`，经营活动产生的现金流量净额为 **4,727,652,873.85 元**。[查看原页](https://static.cninfo.com.cn/finalpage/2025-04-28/1223320623.PDF#page=75)
- 合并利润表第 72 页 `P072L004`，净利润为 **5,706,611,578.81 元**。[查看原页](https://static.cninfo.com.cn/finalpage/2025-04-28/1223320623.PDF#page=72)

混合检索基线选入了净利润原行，遗漏了经营现金流量净额，模型因而拒答。按科目选行后，两笔原数和引用都通过核验。差额为 −978,958,704.96 元，四舍五入得 **−9.79 亿元**。可按题号 `E01_CFO_PROFIT_GAP` 对照[归档的模型答卷](../examples/E01_CFO_PROFIT_GAP.answer.json)和[逐题成绩](core-results.csv)。

## 中航沈飞：数值正确，引用行缺少所报金额

**问题**　2024 年度合并经营现金流量净额，比 2023 年同期增加了多少亿元？

基线选中了合并现金流量表第 97 页 `P097L053`。该行列出本期 **−3,741,910,974.10 元**和上期 **−4,393,064,953.83 元**，两者相减为 **6.51 亿元**。[查看原页](https://static.cninfo.com.cn/finalpage/2025-04-01/1222973339.PDF#page=97)

换用科目选行法后，这条净额行遗漏了。模型从第 19 页的流入、流出小计推算出了相同结果，但引用的 `P019L023` 和 `P019L026` 均未直接载有填报的净额。程序返回 `insufficient`，该题在主检验中记为错误。这也是“模型算对”和“原数有直接出处”需要分开评价的一个实际例子。[查看第 19 页](https://static.cninfo.com.cn/finalpage/2025-04-01/1222973339.PDF#page=19) · [归档的模型答卷](../examples/E07_CFO_CHANGE.answer.json)

## 用原件复现

从[原披露链接](reports.csv)下载古井贡酒年报，保存为仓库根目录的 `E01.pdf`。安装指定版本的 PDF 读取库，然后运行以下命令。

```shell
python -m pip install -r requirements.txt
python references/check_report.py --doc-id E01 --report E01.pdf
```

脚本首先核对 PDF 文件的 SHA-256，再重跑该公司的 6 道题，并逐题核对按原顺序排列的行号、页码和文字。中航沈飞对应 `E07`。其余 22 家可用同样方式按编号核对。[24 份报告及校验值](reports.csv) · [144 道题及证据指纹](questions.csv)

要进一步检查古井贡酒这笔差额，可以用实验原题选行，再核验封存的答卷。

```shell
python scripts/finreport.py retrieve --report E01.pdf --question "古井贡酒 2024年年度报告。只用该PDF，合并口径。计算2024年1—12月经营活动产生的现金流量净额减去净利润的差额，净利润指包括少数股东损益的总净利润，结果为亿元。四舍五入保留两位小数。区分累计与单季，不得用其他期间替代；缺资料请拒答。" --output evidence.json
python scripts/finreport.py verify --evidence evidence.json --task CFO_PROFIT_GAP --answer examples/E01_CFO_PROFIT_GAP.answer.json
```

预期输出含 `"answer": "-9.79"` 和 `"unit": "亿元"`。复用归档答卷可以单独检查选行和复算，重新调用模型则是一次新的作答。
