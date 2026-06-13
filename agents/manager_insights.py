import json
from pathlib import Path
from statistics import mean

from shared.data_loader import load_json_file, get_workspace_root


class ManagerInsights:
    def __init__(self):
        self.base_path = get_workspace_root()

    def _load_performance(self) -> list[dict]:
        return load_json_file("data/learner_performance.json", []) or []

    def _load_doc_names(self) -> list[str]:
        docs_path = self.base_path / "docs"
        if not docs_path.exists():
            return []

        return sorted([p.name for p in docs_path.glob("*.md") if p.is_file()])

    def run(self, input_data: dict) -> dict:
        performance_records = self._load_performance()
        if not performance_records:
            return {
                "agent": "ManagerInsights",
                "team_stats": {
                    "pass_rate": 0.0,
                    "avg_practice_score": 0.0,
                    "at_risk_certs": [],
                },
                "insight_summary": "No learner performance records are available.",
            }

        pass_count = sum(1 for record in performance_records if record.get("exam_outcome") == "Pass")
        pass_rate = round(pass_count / len(performance_records), 3)
        avg_practice_score = round(mean(record.get("practice_score_avg", 0) for record in performance_records), 2)
        at_risk_certs = sorted(
            {
                record["certification"]
                for record in performance_records
                if record.get("exam_outcome") != "Pass"
            }
        )
        guide_names = self._load_doc_names()
        summary = (
            "Based on learner performance and the available certification guides, "
            f"the team pass rate is {pass_rate:.0%}, the average practice score is {avg_practice_score}, "
            f"and the most at-risk certification(s) are {', '.join(at_risk_certs) if at_risk_certs else 'none'}. "
            f"Reference guides: {', '.join(guide_names)}."
        )

        return {
            "agent": "ManagerInsights",
            "team_stats": {
                "pass_rate": pass_rate,
                "avg_practice_score": avg_practice_score,
                "at_risk_certs": at_risk_certs,
            },
            "insight_summary": summary,
        }
