#!/usr/bin/env python3
"""Audit open-source repository maintenance health and community readiness."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    weight: int
    matched_path: Optional[str]
    recommendation: str


@dataclass
class HealthReport:
    repository: str
    score: int
    grade: str
    checks: List[CheckResult] = field(default_factory=list)
    missing_items: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "repository": self.repository,
            "score": self.score,
            "grade": self.grade,
            "checks": [asdict(c) for c in self.checks],
            "missing_items": self.missing_items,
            "recommendations": self.recommendations,
        }


def _find_non_empty_file(repo_dir: Path, candidates: Sequence[str]) -> Optional[str]:
    for rel in candidates:
        candidate = repo_dir / rel
        if candidate.is_file() and candidate.stat().st_size > 0:
            return rel
    return None


def _find_ci_workflows(repo_dir: Path) -> Optional[str]:
    wf_dir = repo_dir / ".github" / "workflows"
    if not wf_dir.is_dir():
        return None
    workflows = sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml")))
    non_empty = [w for w in workflows if w.is_file() and w.stat().st_size > 0]
    if not non_empty:
        return None
    return ".github/workflows/"


def score_to_grade(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 75:
        return "B"
    if score >= 50:
        return "C"
    return "D"


def audit_repository(repo_dir: Path) -> HealthReport:
    """Evaluate repository files and return a 0-100 health score and improvement checklist."""
    if not repo_dir.exists() or not repo_dir.is_dir():
        raise ValueError(f"Repository directory does not exist: {repo_dir}")

    specs: Tuple[Tuple[str, int, Optional[str], str], ...] = (
        (
            "README.md",
            25,
            _find_non_empty_file(repo_dir, ("README.md", "README.rst", "README.txt", "readme.md")),
            "Add a comprehensive README.md covering project purpose, installation, and usage examples.",
        ),
        (
            "LICENSE",
            25,
            _find_non_empty_file(repo_dir, ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING")),
            "Add an OSI-approved LICENSE file so downstream users know their legal rights.",
        ),
        (
            "SECURITY.md",
            15,
            _find_non_empty_file(repo_dir, ("SECURITY.md", ".github/SECURITY.md", "docs/SECURITY.md")),
            "Add SECURITY.md documenting supported versions and private vulnerability reporting instructions.",
        ),
        (
            "CONTRIBUTING.md",
            10,
            _find_non_empty_file(
                repo_dir, ("CONTRIBUTING.md", ".github/CONTRIBUTING.md", "docs/CONTRIBUTING.md")
            ),
            "Add CONTRIBUTING.md outlining local setup, testing expectations, and pull request guidelines.",
        ),
        (
            ".github/workflows/",
            15,
            _find_ci_workflows(repo_dir),
            "Configure automated CI workflows under .github/workflows/ to run tests and linters on pull requests.",
        ),
        (
            ".gitignore",
            10,
            _find_non_empty_file(repo_dir, (".gitignore",)),
            "Add a .gitignore file to keep build artifacts, caches, and local secrets out of version control.",
        ),
    )

    checks: List[CheckResult] = []
    missing_items: List[str] = []
    recommendations: List[str] = []
    score = 0

    for name, weight, matched, advice in specs:
        passed = matched is not None
        if passed:
            score += weight
        else:
            missing_items.append(name)
            recommendations.append(f"[{name}] (+{weight} pts) {advice}")
        checks.append(
            CheckResult(
                name=name,
                passed=passed,
                weight=weight,
                matched_path=matched,
                recommendation="" if passed else advice,
            )
        )

    final_score = max(0, min(100, score))
    return HealthReport(
        repository=str(repo_dir.resolve()),
        score=final_score,
        grade=score_to_grade(final_score),
        checks=checks,
        missing_items=missing_items,
        recommendations=recommendations,
    )


def format_human_report(report: HealthReport) -> str:
    lines = [
        f"Repository Health Score: {report.score}/100 (Grade: {report.grade})",
        f"Target: {report.repository}",
        "Checks:",
    ]
    for chk in report.checks:
        icon = "PASS" if chk.passed else "MISS"
        detail = f" ({chk.matched_path})" if chk.matched_path else ""
        lines.append(f"  [{icon}] {chk.name:<20} {chk.weight:>2} pts{detail}")

    if report.recommendations:
        lines.append("Improvement Checklist:")
        for rec in report.recommendations:
            lines.append(f"  - {rec}")
    else:
        lines.append("Improvement Checklist: All baseline maintainer health checks passed.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="repo-health-audit",
        description="Audit open-source repository community readiness, security policy, and maintenance hygiene.",
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Path to the repository directory to inspect (default: current directory).",
    )
    parser.add_argument(
        "--min-score",
        type=int,
        default=0,
        help="Exit with code 1 if the computed health score is below this threshold (0-100).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        report = audit_repository(Path(args.path))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(format_human_report(report))

    if report.score < args.min_score:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
