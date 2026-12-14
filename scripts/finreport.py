"""Retrieve financial evidence, prepare an answer request and verify the operands."""

import argparse
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

from answer_guard import FIELDS, validate_and_compute
from repair_selection import repair
from scope_retrieval import Report


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_report(path):
    if path.suffix.lower() == ".pdf":
        try:
            import pymupdf
        except ImportError as error:
            raise ValueError(
                "读取 PDF 需要 PyMuPDF，请先运行 python -m pip install -r requirements.txt。"
            ) from error
        with pymupdf.open(path) as pdf:
            if pdf.needs_pass:
                raise ValueError("请提供已解密且带文字层的 PDF 或分页 JSON。")
            pages = [
                {"page": i, "text": page.get_text(sort=True)}
                for i, page in enumerate(pdf, 1)
            ]
    else:
        payload = read_json(path)
        if not isinstance(payload, dict) or "pages" not in payload:
            raise ValueError('分页 JSON 应包含顶层字段 "pages"。')
        pages = payload["pages"]
    return Report(pages)


def select_evidence(report, question, budget=2048, repair_task=None):
    """Keep the historical C output unchanged unless E is explicitly requested."""
    result = report.retrieve(question, budget)
    if repair_task is None:
        return result
    if repair_task not in FIELDS:
        raise ValueError("补读任务须为六种支持的公式之一。")
    initial = result["lines"]
    lines, actions = repair(report, {"question": question, "task": repair_task}, initial)
    result.update(
        method="strong_scope_repair",
        repair_task=repair_task,
        initial_source_characters=result["source_characters"],
        source_characters=sum(len(row["text"]) + 1 for row in lines),
        added_rows=len(lines) - len(initial),
        actions=actions,
        lines=lines,
    )
    return result


def read_evidence(path):
    data = read_json(path)
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("question"), str)
        or not data["question"].strip()
        or not isinstance(data.get("lines"), list)
    ):
        raise ValueError("证据文件须含 question 和 lines，可由 retrieve 生成。")
    seen = set()
    for line in data["lines"]:
        if not isinstance(line, dict) or not isinstance(line.get("text"), str):
            raise ValueError("证据行需包含 id 和 text。")
        ident = line.get("id")
        if (
            not isinstance(ident, str)
            or not re.fullmatch(r"P[0-9]+L[0-9]+", ident)
            or ident in seen
        ):
            raise ValueError("证据行 id 应为唯一的 PxxxLxxx 标识。")
        seen.add(ident)
    return data


def answer_messages(evidence, task):
    """Build the same provider-neutral messages as the archived input_record()."""
    prompt_path = (
        Path(__file__).resolve().parents[1] / "references" / "answer-prompt.txt"
    )
    system = prompt_path.read_text(encoding="utf-8")
    request = {
        "question": evidence["question"],
        "required_operand_names": FIELDS[task],
        "evidence": [
            {"source_id": line["id"], "text": line["text"]}
            for line in evidence["lines"]
        ],
    }
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(request, ensure_ascii=False)},
    ]


def write_json(payload, output):
    value = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if output is None:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write(value)
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=output.parent, delete=False
        ) as handle:
            temporary = Path(handle.name)
            handle.write(value)
        temporary.replace(output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="财报科目选行、引用核验与指标复算")
    commands = parser.add_subparsers(dest="command", required=True)
    retrieve = commands.add_parser("retrieve", help="从分页 JSON 或 PDF 选择原文证据")
    retrieve.add_argument(
        "--report", type=Path, required=True, help="分页 JSON 或带文字层的 PDF"
    )
    retrieve.add_argument(
        "--question", required=True, help="含主体口径和计算公式的中文问题"
    )
    retrieve.add_argument(
        "--budget", type=int, default=2048, help="证据字符预算，默认 2048，含每行换行"
    )
    retrieve.add_argument(
        "--repair", choices=sorted(FIELDS), help="启用 E，按指定公式补读缺项，补读后可超过首轮预算"
    )
    prompt = commands.add_parser("prompt", help="从证据生成模型消息 JSON")
    verify = commands.add_parser("verify", help="核验答卷的两项引用并按公式复算")
    verify.add_argument(
        "--answer", type=Path, required=True, help="已填写的结构化答卷 JSON"
    )
    for cmd in (prompt, verify):
        cmd.add_argument(
            "--evidence", type=Path, required=True, help="retrieve 生成的证据 JSON"
        )
        cmd.add_argument(
            "--task", choices=sorted(FIELDS), required=True, help="题目对应的指标公式"
        )
    for cmd in (retrieve, prompt, verify):
        cmd.add_argument(
            "--output", type=Path, help="输出 UTF-8 JSON 文件，默认打印到终端"
        )
    args = parser.parse_args()

    try:
        inputs = [
            value
            for name, value in vars(args).items()
            if name != "output" and isinstance(value, Path)
        ]
        if args.output and any(args.output.resolve() == p.resolve() for p in inputs):
            raise ValueError("输出路径与输入文件相同，请为输出指定独立文件。")
        if args.command == "retrieve":
            result = select_evidence(
                read_report(args.report), args.question, args.budget, args.repair
            )
        else:
            evidence = read_evidence(args.evidence)
            if evidence.get("repair_task", args.task) != args.task:
                raise ValueError("任务与补读所用的公式不一致，请核对 --task 和 --repair。")
            if args.command == "prompt":
                result = answer_messages(evidence, args.task)
            else:
                unit = "亿元" if args.task in {"CFO_PROFIT_GAP", "CFO_CHANGE"} else "%"
                question = {
                    "question": evidence["question"],
                    "task": args.task,
                    "unit": unit,
                }
                result = validate_and_compute(
                    question, evidence["lines"], read_json(args.answer)
                )
        write_json(result, args.output)
    except (ValueError, OSError, RuntimeError) as error:
        parser.exit(2, f"错误：{error}\n")


if __name__ == "__main__":
    main()
