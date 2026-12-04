"""Reproduce six archived evidence packets from one report, without a model call."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

REFERENCES = Path(__file__).resolve().parent
sys.path.insert(0, str(REFERENCES.parent / "scripts"))
from finreport import read_report


def evidence_sha256(lines):
    """Hash ordered [id, page, text] triples as compact, unescaped UTF-8 JSON."""
    triples = [[line["id"], line["page"], line["text"]] for line in lines]
    data = json.dumps(triples, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def report_rows(filename, doc_id):
    with (REFERENCES / filename).open(encoding="utf-8-sig", newline="") as handle:
        return [row for row in csv.DictReader(handle) if row["doc_id"] == doc_id]


def check_report(doc_id, path):
    documents = report_rows("reports.csv", doc_id)
    questions = report_rows("questions.csv", doc_id)
    if len(documents) != 1 or len(questions) != 6:
        raise ValueError(f"找不到 {doc_id} 对应的报告和六道核心题，请查阅 reports.csv。")
    passed = True
    if path.suffix.lower() == ".pdf":
        file_hash = hashlib.sha256()
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                file_hash.update(block)
        digest = file_hash.hexdigest()
        expected = documents[0]["pdf_sha256"]
        passed = digest == expected
        print(f"原 PDF SHA-256  {'一致' if passed else '不一致'}  {digest}")
        if not passed:
            print(f"归档 PDF SHA-256  {expected}")
    elif path.suffix.lower() == ".json":
        print("输入为分页 JSON，以下逐题比对原文行指纹。")
    else:
        raise ValueError("请传入 .pdf 或 .json 格式的报告。")

    report = read_report(path)
    matches = 0
    for q in questions:
        lines = report.retrieve(q["question"], budget=2048)["lines"]
        digest = evidence_sha256(lines)
        expected = q["evidence_sha256"]
        match = digest == expected
        matches += int(match)
        print(f"{q['case_id']}  {'一致' if match else '不一致'}  {len(lines)} 行  {digest}")
        if not match:
            print(f"  封存证据 SHA-256  {expected}")
    print(f"{doc_id}（{documents[0]['company']}）证据指纹一致 {matches}/{len(questions)} 题。")
    return passed and matches == len(questions)


def main():
    parser = argparse.ArgumentParser(description="从一份财报复现六道核心题的封存证据行。")
    parser.add_argument("--doc-id", required=True, help="reports.csv 中的报告编号，例如 E01")
    parser.add_argument("--report", type=Path, required=True, help="已下载的财报 PDF 或分页 JSON")
    args = parser.parse_args()
    try:
        return 0 if check_report(args.doc_id, args.report) else 1
    except (ValueError, OSError, RuntimeError) as error:
        parser.exit(2, f"错误：{error}\n")


if __name__ == "__main__":
    sys.exit(main())
