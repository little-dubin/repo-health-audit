# repo-health-audit

Evaluate open-source repository maintenance hygiene, security policy presence, and community readiness with a 0–100 health score—using only the Python standard library.

## Why

Before publishing a package or onboarding external contributors, maintainers need a quick checklist ensuring essential governance, security, and automation files are in place. Missing a `LICENSE`, `SECURITY.md`, or CI workflow creates legal ambiguity, public vulnerability disclosures, and broken pull requests. `repo-health-audit` scores any local repository in milliseconds and prints an actionable remediation checklist.

## Features

- **Zero dependencies**: Pure Python 3.9+ standard library implementation.
- **Essential OSS checks**: Audits `README.md` (25 pts), `LICENSE` (25 pts), `SECURITY.md` (15 pts), `.github/workflows/` CI configuration (15 pts), `CONTRIBUTING.md` (10 pts), and `.gitignore` (10 pts).
- **GitHub convention aware**: Recognizes community health files placed in root, `.github/`, or `docs/`.
- **Actionable checklist & CI gating**: Outputs prioritized improvement steps, letter grades (`A`–`D`), `--min-score` CI gating, and `--json` output.

## Usage

Audit the current repository:

```bash
python src/repo_health_audit.py .
```

Audit a target directory, require a minimum score of `80`, and output JSON:

```bash
python src/repo_health_audit.py /path/to/repo --min-score 80 --json
```

## Example Output

Human-readable output:

```text
Repository Health Score: 75/100 (Grade: B)
Target: /workspace/my-library
Checks:
  [PASS] README.md            25 pts (README.md)
  [PASS] LICENSE              25 pts (LICENSE)
  [MISS] SECURITY.md          15 pts
  [MISS] CONTRIBUTING.md      10 pts
  [PASS] .github/workflows/   15 pts (.github/workflows/)
  [PASS] .gitignore           10 pts (.gitignore)
Improvement Checklist:
  - [SECURITY.md] (+15 pts) Add SECURITY.md documenting supported versions and private vulnerability reporting instructions.
  - [CONTRIBUTING.md] (+10 pts) Add CONTRIBUTING.md outlining local setup, testing expectations, and pull request guidelines.
```

JSON output (`--json`):

```json
{
  "repository": "/workspace/my-library",
  "score": 75,
  "grade": "B",
  "missing_items": [
    "SECURITY.md",
    "CONTRIBUTING.md"
  ]
}
```

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT License — Copyright (c) 2026 Shante Dubin. See [LICENSE](LICENSE).
