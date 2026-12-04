# 指标、题面与答卷

命令行的 `--task` 决定答题所需的两个操作数和复算公式。检索器从中文题面识别科目，因此请同时写明主体、期间和公式中的科目。比如问净利率时写“合并口径，2024 年度净利润占营业收入的百分比”。主实验题面可按任务代码查找。[144 道原题](questions.csv)

| 指标 | 任务代码 | 两笔操作数（按公式次序） | 计算 |
|---|---|---|---|
| 资产负债率 | `C_DEBT` | `liabilities`, `assets` | 负债合计 ÷ 资产总计 × 100% |
| 净利率 | `NET_MARGIN` | `net_profit`, `revenue` | 净利润 ÷ 营业收入 × 100% |
| 经营现金流减净利润 | `CFO_PROFIT_GAP` | `cfo`, `net_profit` | 两者差额，折合亿元 |
| 经营现金流占收入比 | `CFO_REVENUE` | `cfo`, `revenue` | 经营活动产生的现金流量净额 ÷ 营业收入 × 100% |
| 营业收入跨期变化率 | `REVENUE_CHANGE` | `revenue`, `revenue_previous` | （本期 ÷ 对比期 − 1）× 100% |
| 经营现金流跨期差额 | `CFO_CHANGE` | `cfo`, `cfo_previous` | 本期净额减对比期净额，折合亿元 |

## 财报输入

带文字层的 PDF 可以直接传给 `--report`。分页 JSON 的最小结构如下。`page` 是从 1 开始的 PDF 物理页码。`text` 中的换行决定原行编号。更换文本抽取器、合并行或删除空行可能改变引用位置。

```json
{"pages":[{"page":1,"text":"合并资产负债表\n单位：元\n项目  2024年12月31日\n资产总计  100,000.00\n负债合计  40,000.00"}]}
```

## 怎样读写结果

- `retrieve` 生成 `lines`、`source_characters` 和 `scope_fallback` 等字段。`P002L005` 表示物理第 2 页原文本第 5 行。默认预算按选中行的文字字符加每行一次换行计数。
- `prompt` 生成角色为 `system` 和 `user` 的两条消息，后者含问题、操作数名及证据行。模型或人工据此填写 `status`、`operands`、`answer`、`unit`、`reason`。实验使用的提示词可直接查看。[原始提示词](answer-prompt.txt)
- 在 `operands` 中逐笔填写 `name`、`value`、`unit`、`period`、`scope` 和 `source_id`。按原数照录金额，如“12,000.00 万元”填 `"value": "12000.00", "unit": "万元"`。同一科目跨期时，两笔金额可以引用同一行，同时须读清对应列。
- `verify` 检查引用 ID、原行中的金额、合法金额单位、填报主体和期间字段，随后换算为元并按公式保留两位小数。核验通过时的 `semantic_header_certification: false` 表示表头语义仍由读表者判断。例如，同一行可能同时出现本期和上期金额，两个值都能通过“金额在此行”的检查。
- 当题目所需报表、科目或列头缺失时，填写 `"status": "insufficient"`、`"answer": null`，并在 `reason` 说明缺口。证据已给出但模型引用了错误行时，程序也会输出 `insufficient`，并在 `reasons` 中记录失败原因。[拒答示例](../examples/insufficient.json)
