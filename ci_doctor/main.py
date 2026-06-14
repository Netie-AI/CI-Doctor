from rich.console import Console

from ci_doctor.analyze import collect
from ci_doctor.config import Config
from ci_doctor.github_client import GitHubClient
from ci_doctor import report
from ci_doctor.sealion_client import SeaLion

console = Console()


def main():
    cfg = Config()
    console.print(f"[bold]CI-Doctor[/bold] scanning [cyan]{cfg.repo}[/cyan] …")
    gh = GitHubClient(cfg.repo, cfg.github_token, cfg.log_tail_lines)
    llm = SeaLion(cfg.sealion_key, cfg.sealion_base, cfg.sealion_model)
    failures = collect(cfg, gh, llm)
    report.write(failures, out_dir="ci-reports", repo=cfg.repo)
    print(f"Wrote ci-reports/CI_FAILURES.md — {len(failures)} failing jobs.")


if __name__ == "__main__":
    main()
