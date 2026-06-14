# CI-DOCTOR — Build & Execution Plan

See the project root for the live tool. This document mirrors the build plan.

## What it does

**Layer A — `ci-doctor`:** Python CLI that talks to GitHub + SEA-LION and emits a report.

```
GitHub Actions API → fetch failed runs → pull failed jobs + logs + annotations
        ↓
   SEA-LION LLM → per-failure triage → JSON
        ↓
   report.py → ci-reports/CI_FAILURES.md (SUMMARY + APPENDIX)
              → ci-reports/failures.json
              → ci-reports/FIX_NOW.md
```

**Layer B — fix loop:** `.cursor/rules/ci-doctor-fixer.mdc` + `ci-reports/FIX_NOW.md` drive the Cursor agent.

## Quick start

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Unix:    source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill GITHUB_TOKEN, SEA_LION_API_KEY
python -m ci_doctor.main
```

Then in Cursor Agent: open `ci-reports/CI_FAILURES.md` and say **"Fix the CI failures"**.

## Hard rules

1. Secrets only in `.env` (gitignored).
2. RTL/formal failures: understand counterexamples; do not weaken assertions to pass.
3. Never break a passing job.
4. One failure = one focused commit.
5. Idempotent reports for the same CI state.

## Config

- `ci-doctor.config.yaml` — scan window, log tail, domain context for SEA-LION
- `.env` — `GITHUB_TOKEN`, `SEA_LION_API_KEY`, `SEA_LION_MODEL`, `GITHUB_REPO`

## Phase 2 (optional)

Add `.github/workflows/ci-doctor.yml` on `workflow_run` failures to auto-generate reports.
