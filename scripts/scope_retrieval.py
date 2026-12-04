"""Portable strong_scope selector from the frozen Chinese financial-report experiment.

Implements PublicDocument.scope_ids/select in _1116_chinese_main_experiment.py
as called by the strong_scope arm in _1116d_strong_retrieval.py.
"""

from collections import Counter, defaultdict
import math
import re

from statement_rules import ALIASES, make_lines, metric_match, packets, plan, tokenize


def matching_ids(sections, query_plan):
    selected = set()
    for section in sections:
        if section["scope"] not in {query_plan["scope"], "both"}:
            continue
        metrics = [m for m in query_plan["metrics"] if ALIASES[m][0] == section["kind"]]
        if not metrics:
            continue
        lines = section["lines"]
        hit_pages = set()
        for i, line in enumerate(lines):
            # A PDF can split a row label across two lines.
            window = " ".join(row["text"] for row in lines[i : i + 2])
            if any(metric_match(window, m) for m in metrics):
                selected.update(row["id"] for row in lines[max(0, i - 1) : i + 3])
                hit_pages.add(line["page"])
        if hit_pages:
            selected.update(row["id"] for row in lines[:10])
            for page in hit_pages:
                header = [row for row in lines if row["page"] == page][:5]
                selected.update(row["id"] for row in header)
    return selected


def fallback_ids(lines, question, query_plan):
    """BM25 scores page candidates with IDF and average length over individual lines."""
    names = {"balance": "资产负债表", "income": "利润表", "cashflow": "现金流量表"}
    aliases = " ".join(
        ALIASES[m][1] + " " + names[ALIASES[m][0]] for m in query_plan["metrics"]
    )
    scope = "母公司 本行 公司" if query_plan["scope"] == "parent" else "合并 集团"
    terms = set(tokenize(question + " " + aliases + " " + scope))
    pages = defaultdict(list)
    document_frequency = Counter()
    token_count = 0
    for line in lines:
        pages[line["page"]].append(line)
        tokens = tokenize(line["text"])
        token_count += len(tokens)
        document_frequency.update(set(tokens))
    count = len(lines)
    average = max(1, token_count / count)
    idf = {
        term: math.log(
            1
            + (count - document_frequency[term] + 0.5)
            / (document_frequency[term] + 0.5)
        )
        for term in terms
    }

    def page_score(page):
        counts = Counter(tokenize("\n".join(row["text"] for row in pages[page])))
        normalization = 1.5 * (0.25 + 0.75 * sum(counts.values()) / average)
        return sum(
            idf[t] * counts[t] * 2.5 / (counts[t] + normalization)
            for t in terms
            if counts[t]
        )

    top = sorted(pages, key=lambda p: (-page_score(p), p))[:4]
    nearby = {p + offset for p in top for offset in (-1, 0, 1)}
    return {row["id"] for p in nearby for row in pages.get(p, [])}


class Report:
    """Index once and select evidence for one or more questions."""

    def __init__(self, pages):
        if not isinstance(pages, list) or not pages:
            raise ValueError("pages 应为非空数组，每项包含 page 和 text。")
        numbers = set()
        for page in pages:
            if not isinstance(page, dict) or not isinstance(page.get("text"), str):
                raise ValueError("分页项必须包含字符串 text。")
            number = page.get("page")
            if type(number) is not int or number < 1 or number in numbers:
                raise ValueError("page 必须是唯一的正整数，表示 PDF 物理页码。")
            numbers.add(number)
        ordered = sorted(pages, key=lambda p: p["page"])
        original = make_lines({"pages": ordered})
        if not original:
            raise ValueError("没有可读取的文字。扫描件请先 OCR 并保留原页码和换行。")
        self.sections = packets(original)
        self.lines = [
            dict(line, text=re.sub(r"\s+", " ", line["text"]).strip())
            for line in original
        ]

    def retrieve(self, question, budget=2048):
        if not isinstance(question, str) or not question.strip():
            raise ValueError("问题不能为空。")
        if type(budget) is not int or budget < 1:
            raise ValueError("budget 必须是正整数。")
        query_plan = plan(question)
        ids = matching_ids(self.sections, query_plan)
        fallback = not ids
        if fallback:
            ids = fallback_ids(self.lines, question, query_plan)

        kept = []
        used = 0
        for line in self.lines:
            if line["id"] in ids:
                cost = len(line["text"]) + 1
                if used + cost <= budget:
                    kept.append(line)
                    used += cost
        return {
            "question": question,
            "method": "strong_scope",
            "budget": budget,
            "source_characters": used,
            "scope_fallback": fallback,
            "query_plan": query_plan,
            "lines": kept,
        }
