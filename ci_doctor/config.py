import os
import yaml
from dotenv import load_dotenv

load_dotenv()


class Config:
    def __init__(self, path="ci-doctor.config.yaml"):
        with open(path) as f:
            y = yaml.safe_load(f) or {}
        self.github_token = _require("GITHUB_TOKEN")
        self.sealion_key = _require("SEA_LION_API_KEY")
        self.sealion_model = os.environ.get(
            "SEA_LION_MODEL", "aisingapore/Qwen-SEA-LION-v4.5-27B-IT"
        )
        self.sealion_base = "https://api.sea-lion.ai/v1"
        self.repo = os.environ.get("GITHUB_REPO") or y.get("repo")
        self.scan_runs = int(y.get("scan_runs", 40))
        self.max_age_days = int(y.get("max_age_days", 14))
        self.log_tail_lines = int(y.get("log_tail_lines", 250))
        self.domain_context = y.get("domain_context", "")
        self.severity_rubric = y.get("severity_rubric", "")


def _require(name):
    v = os.environ.get(name)
    if not v:
        raise SystemExit(f"Missing env var {name}. Add it to .env (do not hardcode).")
    return v
