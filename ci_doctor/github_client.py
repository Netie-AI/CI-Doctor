import datetime

import requests

API = "https://api.github.com"


class GitHubClient:
    def __init__(self, repo, token, log_tail_lines=250):
        self.repo = repo
        self.s = requests.Session()
        self.s.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            }
        )
        self.log_tail_lines = log_tail_lines

    def _get(self, url, **kw):
        r = self.s.get(url, **kw)
        r.raise_for_status()
        return r

    def failed_runs(self, scan_runs=40, max_age_days=14):
        url = f"{API}/repos/{self.repo}/actions/runs?per_page={scan_runs}"
        runs = self._get(url).json().get("workflow_runs", [])
        cutoff = None
        if max_age_days > 0:
            cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(
                days=max_age_days
            )
        out = []
        for run in runs:
            if run.get("conclusion") != "failure":
                continue
            if cutoff:
                created = datetime.datetime.fromisoformat(
                    run["created_at"].replace("Z", "+00:00")
                )
                if created < cutoff:
                    continue
            out.append(run)
        return out

    def failed_jobs(self, run_id):
        url = f"{API}/repos/{self.repo}/actions/runs/{run_id}/jobs?per_page=100"
        jobs = self._get(url).json().get("jobs", [])
        return [j for j in jobs if j.get("conclusion") == "failure"]

    def job_log_tail(self, job_id):
        url = f"{API}/repos/{self.repo}/actions/jobs/{job_id}/logs"
        try:
            r = self._get(url, allow_redirects=True)
            text = r.text
            lines = text.splitlines()
            return "\n".join(lines[-self.log_tail_lines :])
        except Exception as e:
            return f"(could not fetch log: {e})"

    def annotations(self, job):
        url = job.get("check_run_url")
        if not url:
            return []
        try:
            data = self._get(url + "/annotations").json()
            return [
                {
                    "level": a.get("annotation_level"),
                    "message": a.get("message"),
                    "path": a.get("path"),
                    "line": a.get("start_line"),
                    "title": a.get("title"),
                }
                for a in data
            ]
        except Exception:
            return []
