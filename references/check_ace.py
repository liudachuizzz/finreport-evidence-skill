"""Recount the new-company comparison or reproduce one report's C/E evidence."""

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
            and Decimal(row[field]) == Decimal(row["reference"]))


def recount(cases, codes):
    tokens = {}
    for arm in "ACE":
        direct = sum(correct(r, arm, "direct") for r in cases)
        final = sum(correct(r, arm) for r in cases)
        tokens[arm] = sum(int(r[arm + "_tokens"]) for r in cases)
        print(f"{arm}  直接 {direct}/144  复算 {final}/144  输入 {tokens[arm]:,} tokens")
    for arm in "CA":
        pairs = defaultdict(list)
        for r in cases:
            pairs[codes[r["doc_id"]]].append(int(correct(r, "E")) - int(correct(r, arm)))
        delta = [v for group in pairs.values() for v in group]
        lo, hi = interval(pairs)
        print(f"{arm} → E  错转对 {delta.count(1)}  对转错 {delta.count(-1)}  "
              f"变化 {100 * sum(delta) / len(delta):+.2f} 个百分点  95% 区间 [{lo:.2f}, {hi:.2f}]")
    print(f"E 新增证据 {sum(int(r['added_rows']) > 0 for r in cases)} 题  "
          f"相对 A 节省输入 {1 - tokens['E'] / tokens['A']:.2%}")


def check_pdf(doc, path, cases):
    if hashlib.sha256(path.read_bytes()).hexdigest() != doc["pdf_sha256"]:
        raise ValueError("PDF 与归档版本不同，请核对 ace-reports.csv。")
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
    parser.add_argument("--doc-id")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    docs = {r["doc_id"]: r for r in rows("ace-reports.csv")}
    cases = rows("ace-results.csv")
    codes = {key: doc["stock_code"] for key, doc in docs.items()}
    if (len(set(codes.values())) != 24 or len(docs) != 24 or len(cases) != 144
            or len({r["case_id"] for r in cases}) != 144
            or any(len({r["task"] for r in cases if r["doc_id"] == k}) != 6 for k in docs)):
        parser.error("应有 24 家公司，每家六道不同题型。")
    if args.doc_id is None and args.report is None:
        recount(cases, codes)
    elif args.doc_id in docs and args.report:
        try:
            check_pdf(docs[args.doc_id], args.report,
                      [r for r in cases if r["doc_id"] == args.doc_id])
        except (ValueError, OSError, RuntimeError) as error:
            parser.error(str(error))
    else:
        parser.error("请同时提供 --doc-id G01 至 G24 和 --report 及对应 PDF 路径。")


if __name__ == "__main__":
    main()
