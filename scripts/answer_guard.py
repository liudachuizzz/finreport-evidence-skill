"""Source-line checks and six deterministic financial formulas.

Ported from _1116c_e2e_runner_v3.py, also used by _1116d_answer_runner.py.
Period, scope and amount unit are supplied by the reader of the evidence.
"""

import collections
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
import unicodedata

FIELDS = {
    "C_DEBT": ["liabilities", "assets"],
    "NET_MARGIN": ["net_profit", "revenue"],
    "CFO_PROFIT_GAP": ["cfo", "net_profit"],
    "CFO_REVENUE": ["cfo", "revenue"],
    "REVENUE_CHANGE": ["revenue", "revenue_previous"],
    "CFO_CHANGE": ["cfo", "cfo_previous"],
}


def norm(t):
    return unicodedata.normalize("NFKC", str(t)).replace("−", "-").replace("－", "-")


def decimal_value(v):
    if not isinstance(v, (str, int, float)) or isinstance(v, bool):
        raise ValueError("invalid value type")
    s = norm(v).strip().replace(",", "").replace(" ", "")
    if re.fullmatch(r"\(\d+(?:\.\d+)?\)", s):
        s = "-" + s[1:-1]
    if not re.fullmatch(r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)", s):
        raise ValueError("not a literal decimal")
    x = Decimal(s)
    if not x.is_finite():
        raise ValueError("not finite")
    return x


def row_numbers(t):
    s = norm(t)
    s = re.sub(r"(?<=[,.])\s+(?=\d)", "", s)
    s = re.sub(r"(?<=\d)\s+(?=[,.])", "", s)
    out = set()
    for m in re.finditer(
        r"(?<![\d.])(\(?[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\)?)(?![\d.])", s
    ):
        try:
            out.add(decimal_value(m.group(1)))
        except (ValueError, InvalidOperation):
            pass
    return out


def canonical_unit(u):
    s = norm(u).strip()
    s = re.sub(r"(?i)人民币|RMB|CNY|单位|币种|[:：\s()]", "", s).replace("圆", "元")
    return {
        "元": "元",
        "千元": "千元",
        "万元": "万元",
        "百万元": "百万元",
        "亿元": "亿元",
        "千": "千元",
        "万": "万元",
        "亿": "亿元",
        "%": "%",
        "百分比": "%",
        "百分数": "%",
    }.get(s)


def multiplier(u):
    return {
        "元": Decimal(1),
        "千元": Decimal(1000),
        "万元": Decimal(10000),
        "百万元": Decimal(1000000),
        "亿元": Decimal(100000000),
    }.get(canonical_unit(u))


def compute(task, x):
    if task == "C_DEBT":
        v = x["liabilities"] / x["assets"] * 100
    elif task == "NET_MARGIN":
        v = x["net_profit"] / x["revenue"] * 100
    elif task == "CFO_PROFIT_GAP":
        v = (x["cfo"] - x["net_profit"]) / Decimal(100000000)
    elif task == "CFO_REVENUE":
        v = x["cfo"] / x["revenue"] * 100
    elif task == "REVENUE_CHANGE":
        v = (x["revenue"] / x["revenue_previous"] - 1) * 100
    elif task == "CFO_CHANGE":
        v = (x["cfo"] - x["cfo_previous"]) / Decimal(100000000)
    else:
        raise ValueError("unknown formula")
    return str(v.quantize(Decimal(".01"), rounding=ROUND_HALF_UP))


def requested_scope(q):
    s = norm(q["question"]).replace(" ", "")
    if any(x in s for x in ["本行口径", "银行自身口径"]):
        return "bank"
    if "母公司口径" in s:
        return "parent"
    if "合并口径" in s:
        return "consolidated"
    return "unknown"


def scope_compatible(q, scope):
    s = norm(scope).replace(" ", "")
    want = requested_scope(q)
    if want == "consolidated":
        return any(x in s for x in ["合并", "集团"]) and not any(
            x in s for x in ["母公司", "本行", "母行", "单体"]
        )
    if want == "bank":
        return any(x in s for x in ["本行", "母行", "银行单体", "单体"]) and not any(
            x in s for x in ["合并", "集团", "母公司"]
        )
    if want == "parent":
        return any(
            x in s for x in ["母公司", "公司单体", "公司本部", "单体"]
        ) and not any(x in s for x in ["合并", "集团", "本行"])
    return False


def validate_and_compute(q, evidence, p):
    fail = lambda msg: {
        "status": "insufficient",
        "answer": None,
        "unit": q["unit"],
        "operands_yuan": {},
        "reasons": [msg],
    }
    if not isinstance(p, dict):
        return fail("invalid JSON object")
    if p.get("status") != "answer":
        return fail("model did not answer")
    task = q["task"]
    if task not in FIELDS:
        return fail("non_target_document_has_no_calculation")
    ops = p.get("operands")
    wanted = FIELDS[task]
    if (
        not isinstance(ops, list)
        or len(ops) != 2
        or any(not isinstance(o, dict) for o in ops)
    ):
        return fail("two operands required")
    if any(not isinstance(o.get("name"), str) for o in ops) or collections.Counter(
        o.get("name") for o in ops
    ) != collections.Counter(wanted):
        return fail("operand names do not match task")
    lines = {l["id"]: l["text"] for l in evidence}
    values = {}
    checks = []
    for o in ops:
        try:
            value = decimal_value(o.get("value"))
        except (ValueError, InvalidOperation):
            return fail("invalid decimal operand")
        sid = o.get("source_id")
        if not isinstance(sid, str) or sid not in lines:
            return fail("cited ID not in supplied evidence")
        if value not in row_numbers(lines[sid]):
            return fail("operand not present at cited original row")
        mul = multiplier(o.get("unit", ""))
        if mul is None:
            return fail("unknown amount unit")
        scope = norm(o.get("scope", ""))
        if not scope_compatible(q, scope):
            return fail("scope does not match public question")
        period = str(o.get("period", "")).strip()
        if (
            not period
            or period.lower() in ["null", "none", "unknown"]
            or period in ["未知", "不详", "未说明"]
        ):
            return fail("period absent")
        values[o["name"]] = value * mul
        checks.append(
            {
                "name": o["name"],
                "source_id": sid,
                "value_exactly_present": True,
                "amount_unit": canonical_unit(o["unit"]),
                "declared_period": period,
                "declared_scope": scope,
            }
        )
    try:
        answer = compute(task, values)
    except (InvalidOperation, ValueError, ZeroDivisionError):
        return fail("undefined financial calculation")
    return {
        "status": "answer",
        "answer": answer,
        "unit": q["unit"],
        "operands_yuan": {k: str(v) for k, v in values.items()},
        "reasons": [],
        "source_bound_checks": checks,
        "semantic_header_certification": False,
    }
