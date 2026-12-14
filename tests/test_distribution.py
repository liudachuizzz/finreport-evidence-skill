"""Check project layouts, portable CLI behavior and public score tables offline."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "references")]
from install import FILES, LOCATIONS, NAME
from check_ace import correct, rows, similar_tokens


def run_python(*args, cwd, success=True):
    result = subprocess.run(
        [sys.executable, "-B", "-X", "utf8", *args], cwd=cwd,
        capture_output=True, encoding="utf-8"
    )
    if (result.returncode == 0) != success:
        raise AssertionError(result.stderr or result.stdout)
    return result.stdout


class PortableSkillTest(unittest.TestCase):
    def test_project_layouts_and_existing_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "财报 项目"
            project.mkdir()
            for target, relative in LOCATIONS.items():
                with self.subTest(target=target):
                    run_python(ROOT / "install.py", "--target", target, "--project", project, cwd=tmp)
                    skill = project / relative / NAME
                    self.assertTrue((skill / "SKILL.md").is_file())
                    cli = skill / "scripts/finreport.py"
                    evidence = project / f"{target}.json"
                    run_python(cli, "retrieve", "--report", skill / "examples/report.pages.json",
                               "--question", "合并口径，2024年末资产负债率是多少？",
                               "--repair", "C_DEBT", "--output", evidence, cwd=project)
                    result = run_python(cli, "verify", "--evidence", evidence, "--task", "C_DEBT",
                                        "--answer", skill / "examples/answer.json", cwd=project)
                    self.assertEqual(json.loads(result)["answer"], "37.50")
            existing = project / LOCATIONS["manual"] / NAME / "SKILL.md"
            existing.write_text("local changes", encoding="utf-8")
            run_python(ROOT / "install.py", "--target", "manual", cwd=project, success=False)
            self.assertEqual(existing.read_text(encoding="utf-8"), "local changes")

    def test_zip_contains_only_runtime_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "技能包.zip"
            run_python(ROOT / "install.py", "--zip", archive, cwd=tmp)
            with ZipFile(archive) as z:
                self.assertEqual(set(z.namelist()), {f"{NAME}/{name}" for name in FILES})
                self.assertIsNone(z.testzip())
            run_python(ROOT / "install.py", "--zip", archive, cwd=tmp, success=False)


class PublishedResultsTest(unittest.TestCase):
    def test_counts_and_tokens(self):
        for arms, direct, final, tokens in [
            ("ABCDE", [142, 113, 122, 128, 135], [144, 116, 130, 134, 144],
             [25759602, 403500, 180211, 214709, 186022]),
            ("ACE", [142, 134, 138], [144, 137, 142], [24702636, 186966, 193553]),
        ]:
            cases = rows(f"{arms.lower()}-results.csv")
            self.assertEqual(len(cases), 144)
            for stage, expected in (("direct", direct), ("final", final)):
                self.assertEqual([sum(correct(r, a, stage) for r in cases) for a in arms], expected)
            self.assertEqual([sum(int(r[a + "_tokens"]) for r in cases) for a in arms], tokens)

    def test_matched_subset(self):
        cases = rows("abcde-results.csv")
        near = [r for r in cases if similar_tokens(int(r["B_tokens"]), int(r["E_tokens"]))]
        self.assertEqual([r["case_id"] for r in near], ["E07_CFO_CHANGE"])
        self.assertTrue(correct(near[0], "B") and correct(near[0], "E"))


if __name__ == "__main__":
    unittest.main()
