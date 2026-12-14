"""Recount ACE or ABCDE, or reproduce one report's C/E evidence."""

import argparse
import csv
from collections import defaultdict
from decimal import Decimal
import hashlib
from pathlib import Path

from check_report import evidence_sha256
from finreport import read_report, select_evidence
from recount import interval


def rows(name):
    with Path(__file__).with_name(name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def correct(row, arm, stage="final"):
    field = f"{arm}_{stage}"
    return (row[field] != "" and row[field + "_unit"] == row["unit"]
            and Decimal(row[field]) in {Decimal(v) for v in row["reference"].split("|")})


def recount(cases, codes, arms="ACE"):
    print(f"{arms}  {len(cases)} 题")
    tokens = {}
    for arm in arms:
        direct = sum(correct(r, arm, "direct") for r in cases)
        final = sum(correct(r, arm) for r in cases)
        tokens[arm] = sum(int(r[arm + "_tokens"]) for r in cases)
        print(f"{arm}  直接 {direct}/{len(cases)} ({direct/len(cases):.2%})  "
              f"复算 {final}/{len(cases)} ({final/len(cases):.2%})  输入 {tokens[arm]:,} tokens")
    comparisons = ["CE", "AE"]
    if "B" in arms:
        comparisons += ["BC", "BE", "CD"]
    for arm, other in comparisons:
        pairs = defaultdict(list)
        for r in cases:
            pairs[codes[r["doc_id"]]].append(int(correct(r, other)) - int(correct(r, arm)))
        delta = [v for group in pairs.values() for v in group]
        lo, hi = interval(pairs)
        print(f"{arm} → {other}  错转对 {delta.count(1)}  对转错 {delta.count(-1)}  "
              f"变化 {100 * sum(delta) / len(delta):+.2f} 个百分点  95% 区间 [{lo:.2f}, {hi:.2f}]")
    print(f"E 新增证据 {sum(int(r['added_rows']) > 0 for r in cases)} 题  "
          f"相对 A 节省输入 {1 - tokens['E'] / tokens['A']:.2%}")
    if "B" in arms:
        for arm in "CE":
            print(f"{arm} 相对 B 节省输入 {1 - tokens[arm] / tokens['B']:.2%}")
        # A descriptive check only. The original trial did not fix input token counts.
        near = [r for r in cases if similar_tokens(int(r["B_tokens"]), int(r["E_tokens"]))]
        print(f"B 和 E 输入 token 相差不超过较小值 10% 的题数 {len(near)}")
        print(f"C 和 D 证据相同的题数 {sum(r['C_sha256'] == r['D_sha256'] for r in cases)}")


def similar_tokens(a, b):
    return 10 * max(a, b) <= 11 * min(a, b)


def check_pdf(doc, path, cases):
    if hashlib.sha256(path.read_bytes()).hexdigest() != doc["pdf_sha256"]:
        raise ValueError("PDF 与归档版本不同，请核对本轮财报清单。")
    report = read_report(path)
    for r in cases:
        c = select_evidence(report, r["question"])["lines"]
        e = select_evidence(report, r["question"], repair_task=r["task"])["lines"]
        for arm, lines in (("C", c), ("E", e)):
            if evidence_sha256(lines) != r[arm + "_sha256"]:
                raise ValueError(f"{r['case_id']} {arm} 证据不同，请核对 PyMuPDF 版本。")
        if len(e) - len(c) != int(r["added_rows"]):
            raise ValueError(f"{r['case_id']} 补读行数不同。")
        print(f"{r['case_id']}  C、E 指纹一致  新增 {len(e) - len(c)} 行")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", choices=("ace", "abcde"), default="ace")
    parser.add_argument("--doc-id")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    reports = "ace-reports.csv" if args.experiment == "ace" else "reports.csv"
    docs = {r["doc_id"]: r for r in rows(reports)}
    cases = rows(args.experiment + "-results.csv")
    codes = {key: doc["stock_code"] for key, doc in docs.items()}
    if (len(set(codes.values())) != 24 or len(docs) != 24 or len(cases) != 144
            or len({r["case_id"] for r in cases}) != 144
            or any(len({r["task"] for r in cases if r["doc_id"] == k}) != 6 for k in docs)):
        parser.error("应有 24 家公司，每家六道不同题型。")
    if args.doc_id is None and args.report is None:
        recount(cases, codes, args.experiment.upper())
    elif args.doc_id in docs and args.report:
        try:
            check_pdf(docs[args.doc_id], args.report,
                      [r for r in cases if r["doc_id"] == args.doc_id])
        except (ValueError, OSError, RuntimeError) as error:
            parser.error(str(error))
    else:
        parser.error(f"请同时提供 {reports} 中的 --doc-id 和对应的 --report PDF 路径。")


if __name__ == "__main__":
    main()
