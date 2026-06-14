import json
import os
from datetime import datetime, timezone

from rich.console import Console

console = Console()

FIXER_PROMPT = """# Fix CI Failures — OpenHBM

Use the `.cursor/rules/ci-doctor-fixer.mdc` rule. Work the summary table top-to-bottom.

## Summary
{summary_table}

**Triage order:** fix blockers → high → medium → low.

Full details: `ci-reports/CI_FAILURES.md`
"""


def write(failures, out_dir="ci-reports", repo="Netie-AI/OpenHBM"):
    os.makedirs(out_dir, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    n = len(failures)

    md_path = os.path.join(out_dir, "CI_FAILURES.md")
    json_path = os.path.join(out_dir, "failures.json")
    fix_path = os.path.join(out_dir, "FIX_NOW.md")

    if n == 0:
        green_md = f"""# CI Failure Report — {repo}
_Generated {ts} · 0 failing jobs_

## Summary

✅ **CI is green** — no failed jobs found in the configured scan window.

---
"""
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(green_md)
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump({"generated_at": ts, "repo": repo, "failures": []}, f, indent=2)
        with open(fix_path, "w", encoding="utf-8") as f:
            f.write("# Fix CI Failures\n\n✅ CI is green — nothing to fix.\n")
        console.print(f"[green]Wrote {md_path} — CI is green.[/green]")
        return

    summary_rows = []
    appendix_parts = []

    for i, f in enumerate(failures, 1):
        t = f["triage"]
        sev = t.get("severity", "medium")
        cat = t.get("category", "other")
        root = t.get("root_cause", "unknown")
        conf = t.get("confidence", 0.0)
        job = f["job"]

        summary_rows.append(
            f"| {i} | {sev} | {job} | {cat} | {root} | {conf:.2f} |"
        )

        files = t.get("files_to_inspect") or []
        files_md = ", ".join(f"`{p}`" for p in files) if files else "_(none)_"
        verify = t.get("verify_command") or "_(none)_"

        ann_lines = []
        for a in f.get("annotations") or []:
            level = a.get("level", "notice")
            path = a.get("path") or "?"
            line = a.get("line") or "?"
            msg = a.get("message") or a.get("title") or ""
            ann_lines.append(f"  - {level} `{path}:{line}` — {msg}")
        ann_block = "\n".join(ann_lines) if ann_lines else "  - _(none)_"

        appendix_parts.append(
            f"""### [{i}] {job} — {sev}
- **Workflow / run:** [{f.get('workflow', 'workflow')}]({f.get('run_url', '#')})  ·  **Job:** [{job}]({f.get('job_url', '#')})
- **Root cause:** {root}
- **Suggested fix:** {t.get('suggested_fix', '_(none)_')}
- **Files to inspect:** {files_md}
- **Verify with:** `{verify}`
- **Annotations:**
{ann_block}
- <details><summary>Log tail (last lines)</summary>

  ```
{f.get('log_tail', '')}
  ```
  </details>
"""
        )

    summary_table = "\n".join(summary_rows)
    header = f"""# CI Failure Report — {repo}
_Generated {ts} · {n} failing jobs_

## Summary
| # | Severity | Job | Category | Root cause | Confidence |
|---|----------|-----|----------|------------|------------|
{summary_table}

**Triage order:** fix blockers → high → medium → low.

---

## Appendix
"""
    full_md = header + "\n".join(appendix_parts)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(full_md)

    payload = {
        "generated_at": ts,
        "repo": repo,
        "failures": failures,
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    fix_md = FIXER_PROMPT.format(summary_table=_fix_now_table(failures))
    with open(fix_path, "w", encoding="utf-8") as f:
        f.write(fix_md)

    console.print(f"[yellow]Wrote {md_path} — {n} failing jobs.[/yellow]")


def _fix_now_table(failures):
    lines = [
        "| # | Severity | Job | Category | Root cause | Confidence |",
        "|---|----------|-----|----------|------------|------------|",
    ]
    for i, f in enumerate(failures, 1):
        t = f["triage"]
        lines.append(
            f"| {i} | {t.get('severity', '?')} | {f['job']} | "
            f"{t.get('category', '?')} | {t.get('root_cause', '?')} | "
            f"{t.get('confidence', 0):.2f} |"
        )
    return "\n".join(lines)
