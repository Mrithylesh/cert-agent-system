import os

from shared.azure_client import get_chat_client
from shared.data_loader import load_json_file


class LearningPathCurator:
    def __init__(self):
        try:
            self.client = get_chat_client()
        except Exception:
            self.client = None

        self.cert_data = load_json_file("data/certification_seed.json", {}).get("certifications", [])

    def _lookup_certification(self, topic: str) -> dict | None:
        for cert in self.cert_data:
            if cert.get("id") == topic:
                return cert
        return None

    def _build_summary(self, certification: dict) -> str:
        prompt = (
            "Create one short sentence describing the learning recommendation using only the following "
            "grounded data. Do not invent any new skills or hours.\n\n"
            f"Certification: {certification['id']}\n"
            f"Skills: {', '.join(certification['skills'])}\n"
            f"Recommended hours: {certification['recommended_hours']}\n\n"
            "Write a concise human-readable summary that explains why this certification plan is useful."
        )

        if not self.client:
            return "unavailable"

        try:
            response = self.client.chat.completions.create(
                model=os.environ["AZURE_AI_MODEL_DEPLOYMENT"],
                messages=[
                    {"role": "system", "content": "You must use only the grounded data provided in the prompt."},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=80,
            )
            return response.choices[0].message.content.strip()
        except Exception:
            return "unavailable"

    def run(self, input_data: dict) -> dict:
        topics = input_data.get("topics", [])
        recommendations = []

        for topic in topics:
            cert = self._lookup_certification(topic)
            if cert is None:
                recommendations.append(
                    {
                        "id": topic,
                        "skills": [],
                        "recommended_hours": 0,
                        "source": "certification_seed.json",
                        "note": "no grounded data available",
                        "summary": f"No grounded data is available for {topic}.",
                    }
                )
                continue

            summary = self._build_summary(cert)
            recommendations.append(
                {
                    "id": cert["id"],
                    "skills": cert["skills"],
                    "recommended_hours": cert["recommended_hours"],
                    "source": "certification_seed.json",
                    "summary": summary,
                }
            )

        return {
            "agent": "LearningPathCurator",
            "recommendations": recommendations,
        }
