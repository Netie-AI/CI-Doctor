def collect(cfg, gh, llm):
    failures = []
    for run in gh.failed_runs(cfg.scan_runs, cfg.max_age_days):
        for job in gh.failed_jobs(run["id"]):
            log_tail = gh.job_log_tail(job["id"])
            anns = gh.annotations(job)
            triage = llm.triage(
                job["name"],
                log_tail,
                anns,
                cfg.domain_context,
                cfg.severity_rubric,
            )
            failures.append(
                {
                    "workflow": run.get("name"),
                    "run_url": run.get("html_url"),
                    "run_id": run["id"],
                    "job": job["name"],
                    "job_url": job.get("html_url"),
                    "started_at": job.get("started_at"),
                    "annotations": anns,
                    "log_tail": log_tail,
                    "triage": triage,
                }
            )
    order = {"blocker": 0, "high": 1, "medium": 2, "low": 3}
    failures.sort(
        key=lambda f: (
            order.get(f["triage"]["severity"], 9),
            -f["triage"].get("confidence", 0),
        )
    )
    return failures
