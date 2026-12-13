import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import repo_health_audit as rha


class TestRepoHealthAudit(unittest.TestCase):
    def test_fully_healthy_repository_scores_100(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Demo\n", encoding="utf-8")
            (root / "LICENSE").write_text("MIT License\n", encoding="utf-8")
            (root / "SECURITY.md").write_text("# Security Policy\n", encoding="utf-8")
            (root / "CONTRIBUTING.md").write_text("# Contributing\n", encoding="utf-8")
            (root / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
            wf = root / ".github" / "workflows"
            wf.mkdir(parents=True)
            (wf / "ci.yml").write_text("name: CI\n", encoding="utf-8")

            report = rha.audit_repository(root)
            self.assertEqual(report.score, 100)
            self.assertEqual(report.grade, "A")
            self.assertEqual(report.missing_items, [])

    def test_empty_repository_scores_zero_and_lists_all_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report = rha.audit_repository(Path(tmp))
            self.assertEqual(report.score, 0)
            self.assertEqual(report.grade, "D")
            self.assertEqual(len(report.missing_items), 6)
            self.assertIn("LICENSE", report.missing_items)
            self.assertIn("SECURITY.md", report.missing_items)

    def test_supports_dot_github_community_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Project\n", encoding="utf-8")
            (root / "LICENSE.md").write_text("MIT\n", encoding="utf-8")
            gh = root / ".github"
            gh.mkdir()
            (gh / "SECURITY.md").write_text("Report privately\n", encoding="utf-8")
            (gh / "CONTRIBUTING.md").write_text("PR guide\n", encoding="utf-8")

            report = rha.audit_repository(root)
            self.assertEqual(report.score, 75)
            self.assertEqual(report.grade, "B")
            self.assertEqual(report.missing_items, [".github/workflows/", ".gitignore"])

    def test_cli_json_and_min_score_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Partial Repo\n", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = rha.main([str(root), "--min-score", "80", "--json"])
            self.assertEqual(code, 1)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["score"], 25)
            self.assertIn("LICENSE", payload["missing_items"])

    def test_nonexistent_directory_returns_error_code(self) -> None:
        code = rha.main(["/nonexistent/path/that/does/not/exist"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
