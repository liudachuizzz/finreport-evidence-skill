# 用同一份财报检查两种结果

[示例财报](report.pages.json) 里的公司和金额均为虚构。第 1 页是母公司资产负债表，第 2 页是合并资产负债表，第 3 页是合并利润表。以下命令从仓库根目录运行，仅使用本地文件。

## 合并口径的资产负债率

```shell
python scripts/finreport.py retrieve --report examples/report.pages.json --question "请按合并口径计算2024年末资产负债率。" --repair C_DEBT --output evidence.json
python scripts/finreport.py verify --evidence evidence.json --task C_DEBT --answer examples/answer.json
```

打开 `evidence.json`，应看到第 2 页的 6 行。第 1 行标出合并口径，第 2 行给出单位，第 3 行说明第一列对应 2024 年末。资产总计在 `P002L004`，负债合计在 `P002L005`。手算为 4,500.00 ÷ 12,000.00 × 100 = **37.50%**。若误取第 1 页母公司的数据，会得到 25.00%。

第一条命令选择证据。第二条读取已填写的[示例答卷](answer.json)，核对金额是否出现在引用行，再用两个操作数重算结果。换成自己的报告时，先核对表头的期间、口径和单位，再填写答卷。

## 同一报告的母公司资产负债率

```shell
python scripts/finreport.py retrieve --report examples/report.pages.json --question "请按母公司口径计算2024年末资产负债率。" --repair C_DEBT --output parent-evidence.json
python scripts/finreport.py verify --evidence parent-evidence.json --task C_DEBT --answer examples/parent.answer.json
```

第 1 页的母公司负债合计 2,000.00 万元，资产总计 8,000.00 万元，资产负债率为 **25.00%**。两个结果的差异来自报表主体。

## 为什么算不出母公司净利率

```shell
python scripts/finreport.py retrieve --report examples/report.pages.json --question "请按母公司口径计算2024年度净利润占营业收入的百分比。" --repair NET_MARGIN --output parent-margin.json
python scripts/finreport.py verify --evidence parent-margin.json --task NET_MARGIN --answer examples/insufficient.json
```

本例的 `scope_fallback` 为 `true`，表示检索器扩大了查找范围。第 3 页的 9,000.00 和 1,350.00 万元来自合并利润表。该页的“归属于母公司股东的净利润”仍属于合并报表。节选里缺少母公司自己的利润表，两个操作数均无出处，因而[示例答卷](insufficient.json)填写 `insufficient`。换一个报告时，需要重新判断回退结果中的证据能否支撑回答。
