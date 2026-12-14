"""Offline regression tests for the optional E evidence selector."""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from answer_guard import validate_and_compute
from finreport import answer_messages, read_json, read_report, select_evidence
from repair_selection import matches, repair
from scope_retrieval import Report


class RepairTest(unittest.TestCase):
    def test_same_report_different_entities(self):
        report = read_report(ROOT / "examples/report.pages.json")
        for scope, filename, expected in (
            ("合并", "answer.json", "37.50"),
            ("母公司", "parent.answer.json", "25.00"),
        ):
            with self.subTest(scope=scope):
                q = f"请按{scope}口径计算2024年末资产负债率。"
                lines = select_evidence(report, q, repair_task="C_DEBT")["lines"]
                task = {"question": q, "task": "C_DEBT", "unit": "%"}
                answer = read_json(ROOT / "examples" / filename)
                self.assertEqual(validate_and_compute(task, lines, answer)["answer"], expected)
                answer["operands"][0]["source_id"] = answer["operands"][1]["source_id"]
                self.assertEqual(validate_and_compute(task, lines, answer)["status"], "insufficient")

    def test_wrapped_label_missed_even_with_unlimited_budget(self):
        report = read_report(ROOT / "examples/wrapped.pages.json")
        q = "合并口径，2025年经营活动产生的现金流量净额占营业收入的百分比？"
        base = select_evidence(report, q)
        self.assertEqual(base, report.retrieve(q))
        self.assertEqual(base["lines"], report.retrieve(q, 100000)["lines"])
        self.assertEqual({r["page"] for r in base["lines"]}, {1})
        result = select_evidence(report, q, repair_task="CFO_REVENUE")
        self.assertEqual(result["lines"], report.lines)
        self.assertEqual(result["added_rows"], 6)
        self.assertEqual(set(result["actions"]), {"cfo"})
        self.assertEqual(result["source_characters"], sum(len(r["text"]) + 1 for r in report.lines))

    def test_complete_and_tiny_initial_budget(self):
        report = read_report(ROOT / "examples/report.pages.json")
        q = "请按合并口径计算2024年末资产负债率。"
        full = select_evidence(report, q, repair_task="C_DEBT")
        self.assertEqual(full["actions"], {})
        self.assertEqual(answer_messages(full, "C_DEBT"), answer_messages(report.retrieve(q), "C_DEBT"))
        tiny = select_evidence(report, q, budget=1, repair_task="C_DEBT")
        self.assertEqual(tiny["initial_source_characters"], 0)
        self.assertEqual(tiny["lines"], full["lines"])
        self.assertEqual({r["page"] for r in tiny["lines"]}, {2})

    def test_two_periods_must_not_join_across_pages(self):
        rows = [{"text": "营业收入 1,000", "page": 1}, {"text": "2,000", "page": 2}]
        self.assertEqual(list(matches(rows, "revenue", 2)), [])
        rows[1]["page"] = 1
        self.assertEqual(list(matches(rows, "revenue", 2)), [(0, 1)])

    def test_alternate_table_for_consolidated_only(self):
        report = Report([{"page": 1, "text": "主要会计数据 单位：元\n项目 2025年 2024年\n营业收入 1,500 1,000"}])
        for scope, expected in (("合并口径", report.lines), ("母公司口径", [])):
            lines, _ = repair(report, {"question": scope + "营业收入变化", "task": "REVENUE_CHANGE"}, [])
            self.assertEqual(lines, expected)


if __name__ == "__main__":
    unittest.main()
