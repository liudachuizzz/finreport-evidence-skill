"""Original public-text rules used by the strong_scope experiment.

Ported from methods_base.py and methods_v4.py in the experiment archive.
The rules operate on physical PDF pages and original splitlines() positions.
"""

import re

TRAD = str.maketrans(
    {
        "資": "资",
        "產": "产",
        "負": "负",
        "債": "债",
        "現": "现",
        "淨": "净",
        "潤": "润",
        "總": "总",
        "計": "计",
        "營": "营",
        "業": "业",
        "歸": "归",
        "屬": "属",
        "權": "权",
        "益": "益",
        "於": "于",
        "東": "东",
        "銀": "银",
        "團": "团",
        "幣": "币",
        "單": "单",
        "萬": "万",
        "額": "额",
        "並": "并",
        "續": "续",
        "綜": "综",
        "會": "会",
        "報": "报",
        "務": "务",
        "經": "经",
        "動": "动",
        "流": "流",
        "潛": "潜",
        "損": "损",
        "數": "数",
        "稅": "税",
        "併": "并",
        "與": "与",
        "變": "变",
        "換": "换",
        "準": "准",
        "則": "则",
        "為": "为",
        "時": "时",
        "間": "间",
        "註": "注",
        "匯": "汇",
    }
)


def norm(t):
    return (
        t.translate(TRAD)
        .replace("−", "-")
        .replace("－", "-")
        .replace("（", "(")
        .replace("）", ")")
    )


def compact(t):
    return re.sub(r"\s+", "", norm(t))


def tokenize(t):
    t = compact(t).lower()
    tokens = re.findall(r"[a-z]+|\d+(?:\.\d+)?", t)
    for a, b in [
        ("资产总额", "资产总计"),
        ("总资产", "资产总计"),
        ("负债总额", "负债合计"),
        ("总负债", "负债合计"),
    ]:
        t = t.replace(a, b)
    for s in re.findall(r"[\u4e00-\u9fff]+", t):
        tokens += [s[i : i + 2] for i in range(len(s) - 1)]
    return tokens


METRICS = {
    "assets": ("balance", "资产总计 资产总额 总资产"),
    "liabilities": ("balance", "负债合计 负债总额 总负债"),
    "net_profit": ("income", "净利润 净亏损"),
    "parent_profit": (
        "income",
        "归属于母公司所有者的净利润 归属于母公司股东的净利润 归母净利润",
    ),
    "revenue": ("income", "营业总收入 营业收入"),
    "cfo": (
        "cashflow",
        "经营活动产生的现金流量净额 经营活动现金流量净额 经营活动产生的现金净流量",
    ),
}


def plan(q):
    c = compact(q)
    scope = (
        "parent"
        if any(t in c for t in ["母公司口径", "本行口径", "银行自身口径"])
        else "consolidated"
    )
    ms = []
    if "资产负债率" in c or ("负债合计" in c and "资产总计" in c):
        ms += ["assets", "liabilities"]
    if any(t in c for t in ["净利润", "净亏损"]):
        ms += ["net_profit"]
    if "归母" in c or "归属于母公司" in c:
        ms += ["parent_profit"]
    if "营业" in c or "净利率" in c:
        ms += ["revenue"]
    if "经营活动" in c and "现金" in c:
        ms += ["cfo"]
    return {"scope": scope, "metrics": list(dict.fromkeys(ms))}


def make_lines(doc):
    out = []
    for p in doc["pages"]:
        for i, line in enumerate(p["text"].splitlines(), 1):
            if line.strip():
                out.append(
                    {
                        "id": f"P{p['page']:03d}L{i:03d}",
                        "page": p["page"],
                        "text": re.sub(" {3,}", "  ", norm(line.strip())),
                    }
                )
    return out


def title(t):
    c = compact(t)
    if len(c) > 85 or re.search(r"(?:\.{2,}|\d[-—]\d)$", c):
        return None
    kinds = [
        (key, pat)
        for key, pat in [
            ("balance", "资产负债表"),
            ("income", "利润表|损益表"),
            ("cashflow", "现金流量表"),
            ("other", "(?:所有者|股东)权益变动表|综合收益表"),
        ]
        if re.search(pat, c)
    ]
    if len(kinds) != 1:
        return None
    kind, pat = kinds[0]
    m = re.search("(" + pat + ")(?:\\(续\\))?$", c)
    if not m:
        return None
    pre = c[: m.start()]
    if any(
        x in pre
        for x in [
            "包括",
            "编制",
            "所列",
            "根据",
            "影响",
            "列示",
            "审计了",
            "对应",
            "调整",
            "相关",
            "下列",
        ]
    ):
        return None
    if any(
        x in pre
        for x in [
            "合并及母公司",
            "合并及公司",
            "合并及银行",
            "合并和银行",
            "合并及本行",
        ]
    ):
        scope = "both"
    elif "合并" in pre or "本集团" in pre:
        scope = "consolidated"
    elif any(x in pre for x in ["母公司", "本公司", "公司", "银行", "本行"]):
        scope = "parent"
    else:
        scope = "unknown"
    return kind, scope


def packets(lines):
    out = []
    cur = None
    for l in lines:
        found = title(l["text"])
        c = compact(l["text"])
        if found:
            kind, scope = found
            if cur and scope == "unknown" and kind == cur["kind"]:
                scope = cur["scope"]
            if cur:
                out.append(cur)
                cur = None
            if kind in ["balance", "income", "cashflow"]:
                cur = {"kind": kind, "scope": scope, "title": l, "lines": []}
        elif re.fullmatch(
            r"(?:[一二三四五六七八九十\d、.]+)?(?:财务报表附注|财务报告附注|合并财务报表附注)",
            c,
        ):
            if cur:
                out.append(cur)
                cur = None
        if cur:
            if l["page"] - cur["title"]["page"] > 6:
                out.append(cur)
                cur = None
            else:
                cur["lines"].append(l)
    if cur:
        out.append(cur)
    return [
        p
        for p in out
        if any(
            re.search(r"\d[\d,]*\.\d{2}|\d{1,3}(?:,\d{3})+", x["text"])
            for x in p["lines"]
        )
    ]


def rowmatch(t, m):
    c = compact(t)
    if m == "assets":
        return bool(re.search(r"(?<![\u4e00-\u9fff])(?:资产总计|资产总额|总资产)", c))
    if m == "liabilities":
        return bool(re.search(r"(?<![\u4e00-\u9fff])(?:负债合计|负债总额|总负债)", c))
    if m == "revenue":
        return bool(re.search(r"(?:营业总收入|营业收入)", c))
    if m == "parent_profit":
        return "归属于母公司" in c and any(x in c for x in ["净利润", "净亏损"])
    if m == "net_profit":
        for mt in re.finditer(r"(?:净利润|净亏损)", c):
            prefix = c[max(0, mt.start() - 22) : mt.start()]
            if not any(x in prefix for x in ["归属于", "扣除", "调整后", "少数股东"]):
                return True
        return False
    if m == "cfo":
        return bool(re.search(r"经营活动[^0-9]{0,16}现金(?:流量|净流量)(?:净额|额)", c))
    return False


ALIASES = {
    **METRICS,
    "parent_profit": (
        "income",
        METRICS["parent_profit"][1]
        + " 归属于本行股东的净利润 归属于本公司股东的净利润",
    ),
}


def metric_match(t, m):
    c = compact(t)
    if (
        m == "parent_profit"
        and any(v in c for v in ["归属于本行股东", "归属于本公司股东"])
        and ("净利润" in c or "净亏损" in c)
    ):
        return True
    return rowmatch(t, m)
