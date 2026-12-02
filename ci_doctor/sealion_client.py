import json

from openai import OpenAI

TRIAGE_SYSTEM = """You are a senior CI/CD + RTL formal-verification engineer.
You triage a single failed CI job and reply with STRICT JSON only — no prose,
no markdown fences. Schema:
{
  "root_cause": "<one sentence>",
  "category": "elaboration|assertion|cover|timeout|lint|infra|other",
  "severity": "blocker|high|medium|low",
  "confidence": 0.0-1.0,
  "suggested_fix": "<concrete, specific action; reference file/line if known>",
  "files_to_inspect": ["path/one.sv", "path/two.sby"],
  "verify_command": "<command that re-checks this fix locally, e.g. sby -f x.sby task>"
}"""


class SeaLion:
    def __init__(self, api_key, base_url, model):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    def triage(self, job_name, log_tail, annotations, domain_context, severity_rubric):
        user = f"""DOMAIN CONTEXT:
{domain_context}

SEVERITY RUBRIC:
{severity_rubric}

FAILED JOB: {job_name}

ANNOTATIONS:
{json.dumps(annotations, indent=2) if annotations else "(none)"}

LOG TAIL:
{log_tail}

Return STRICT JSON per the schema. No commentary."""
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": TRIAGE_SYSTEM},
                    {"role": "user", "content": user},
                ],
                temperature=0.2,
                max_tokens=2000,
            )
            msg = resp.choices[0].message
            raw = (msg.content or "").strip()
            if not raw:
                refusal = getattr(msg, "refusal", None) or ""
                reason = resp.choices[0].finish_reason or "unknown"
                detail = refusal or f"empty response (finish_reason={reason})"
                return {
                    "root_cause": f"SEA-LION returned no content: {detail}",
                    "category": "other",
                    "severity": "medium",
                    "confidence": 0.0,
                    "suggested_fix": "Inspect log tail and annotations manually.",
                    "files_to_inspect": [],
                    "verify_command": "",
                    "_triage_failed": True,
                }
            return _safe_json(raw, job_name)
        except Exception as e:
            return {
                "root_cause": f"SEA-LION triage failed: {e}",
                "category": "other",
                "severity": "medium",
                "confidence": 0.0,
                "suggested_fix": "Inspect log tail and annotations manually.",
                "files_to_inspect": [],
                "verify_command": "",
                "_triage_failed": True,
            }


def _safe_json(raw, job_name):
    if raw.startswith("```"):
        raw = raw.strip("`")
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw
    try:
        return json.loads(raw)
    except Exception:
        return {
            "root_cause": "LLM returned non-JSON; inspect manually.",
            "category": "other",
            "severity": "medium",
            "confidence": 0.0,
            "suggested_fix": raw[:500],
            "files_to_inspect": [],
            "verify_command": "",
            "_parse_failed": True,
        }
