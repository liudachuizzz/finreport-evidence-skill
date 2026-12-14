"""E: detect missing statement rows and expand only their evidence before answering."""

from collections import Counter
import re

from answer_guard import FIELDS
from statement_rules import ALIASES, compact, plan


# Amounts can sit between the first and last characters of a wrapped row label.
AMOUNT = re.compile(r"(?<!\d)[-−(]?(?:\d{1,3}(?:,\d{3})+|\d+\.\d+|\d{5,})(?:\.\d+)?\)?")
PREFIX = re.compile(r"^(?:[一二三四五六七八九十\d()、.．:：]|其中|加)*")
PERIOD = re.compile(r"20\d{2}|本期|上期|年初至|本年|上年|期末|期初")


def matches(rows, metric, count):
    """Yield the shortest label + amount span for each candidate start."""
    names = ALIASES[metric][1].split()
    for start, row in enumerate(rows):
        first = PREFIX.sub("", compact(AMOUNT.sub("", row["text"])))
        if not first or not any(first.startswith(n) or n.startswith(first) for n in names):
            continue
        label = ""
        amounts = 0
        for end in range(start, min(len(rows), start + 3)):
            part = rows[end]
            if part["page"] != row["page"]:
                break
            text = part["text"]
            amounts += len(AMOUNT.findall(text))
            fragment = compact(AMOUNT.sub("", text))
            if not fragment.isdigit():
                label += fragment
            clean = PREFIX.sub("", label)
            if amounts >= count and any(clean.startswith(name) for name in names):
                yield start, end
                break
            if not any(name.startswith(clean) or clean.startswith(name) for name in names):
                break


def other_tables(lines, metric, count):
    """Find a labelled amount in another table with nearby period and unit context."""
    candidates = []
    for start, end in matches(lines, metric, count):
        page = lines[start]["page"]
        headers = [line for line in lines[max(0, start - 14):start] if line["page"] == page]
        text = compact(" ".join(line["text"] for line in headers))
        if "母公司" in text or not PERIOD.search(text) or "元" not in text:
            continue
        rank = ("合并" in text or "集团" in text, "科目" in text or "项目" in text)
        candidates.append((rank, headers + lines[start:end + 1]))
    return max(candidates, key=lambda item: item[0])[1] if candidates else []


def repair(report, question, selected):
    scope = plan(question["question"])["scope"]
    required = Counter(field.removesuffix("_previous") for field in FIELDS[question["task"]])
    original = {row["id"] for row in selected}
    keep = original.copy()
    actions = {}
    for metric, count in required.items():
        sections = [section["lines"] for section in report.sections
                    if section["scope"] in (scope, "both") and section["kind"] == ALIASES[metric][0]]
        hits = [(rows, lo, hi) for rows in sections for lo, hi in matches(rows, metric, count)]
        if any(all(row["id"] in original for row in rows[lo:hi + 1]) for rows, lo, hi in hits):
            continue
        extra = []
        if hits:
            source = "补入主表科目及表头"
            for rows, lo, hi in hits:
                extra.extend(rows[:10])
                extra.extend(rows[max(0, lo - 2):hi + 3])
                extra.extend([r for r in rows if r["page"] == rows[lo]["page"]][:5])
        else:
            source = "补入其他表格"
            if scope == "consolidated":
                extra = other_tables(report.lines, metric, count)
            if not extra:
                source = "补入对应报表"
                extra = [row for rows in sections for row in rows]
        additions = {row["id"] for row in extra} - keep
        keep.update(additions)
        actions[metric] = {"source": source, "added_rows": len(additions)}
    return [row for row in report.lines if row["id"] in keep], actions
