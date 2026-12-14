"""Copy the portable skill to one project, or build a standalone ZIP. No network calls."""

import argparse
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile, ZIP_DEFLATED


ROOT = Path(__file__).resolve().parent
NAME = "finreport-evidence-skill"
LOCATIONS = {
    "agents": ".agents/skills",
    "claude": ".claude/skills",
    "copilot": ".github/skills",
    "cursor": ".cursor/skills",
    "windsurf": ".windsurf/skills",
    "manual": "skills",
}
# Only distribute files needed at runtime. Never include reports or local user output.
FILES = (
    "SKILL.md", "LICENSE", "requirements.txt", "agents/openai.yaml",
    "scripts/finreport.py", "scripts/answer_guard.py", "scripts/repair_selection.py",
    "scripts/scope_retrieval.py", "scripts/statement_rules.py",
    "references/inputs.md", "references/answer-prompt.txt",
    "examples/README.md", "examples/report.pages.json", "examples/wrapped.pages.json",
    "examples/answer.json", "examples/parent.answer.json", "examples/insufficient.json",
)


def install(project, target):
    project = project.resolve(strict=True)
    folder = project / LOCATIONS[target] / NAME
    if not folder.resolve().is_relative_to(project):
        raise ValueError("目标目录指向项目外，请检查技能目录。")
    folder.mkdir(parents=True, exist_ok=False)
    for rel in FILES:
        dst = folder / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        copyfile(ROOT / rel, dst)
    print(f"已安装到 {folder}")
    print(f'读取 PDF 时，请在使用的 Python 环境中运行 python -m pip install -r "{folder / "requirements.txt"}"')


def main():
    parser = argparse.ArgumentParser(description="安装财报取数与复算 Skill，或生成便携压缩包。")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--target", choices=LOCATIONS, help="项目内的技能目录类型")
    mode.add_argument("--zip", type=Path, help="生成一个新的 ZIP 文件")
    parser.add_argument("--project", type=Path, help="已有项目目录，默认当前目录")
    args = parser.parse_args()
    if args.zip and args.project:
        parser.error("--project 只用于安装。")
    try:
        for rel in FILES:
            if not (ROOT / rel).is_file():
                raise ValueError(f"缺少源文件 {rel}，请使用完整仓库。")
        if args.zip:
            with ZipFile(args.zip, "x", compression=ZIP_DEFLATED) as archive:
                for rel in FILES:
                    archive.write(ROOT / rel, f"{NAME}/{rel}")
            print(f"已生成 {args.zip}")
        else:
            install(args.project or Path.cwd(), args.target)
    except FileExistsError as error:
        parser.error(f"路径已存在，未覆盖 {error.filename}")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
