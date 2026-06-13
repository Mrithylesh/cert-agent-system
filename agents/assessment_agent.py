from shared.data_loader import load_text_lines


class AssessmentAgent:
    def __init__(self):
        pass

    def _load_guide_lines(self, certification: str) -> list[str]:
        return load_text_lines(f"docs/{certification}_guide.md")

    def _build_questions(self, certification: str, guide_lines: list[str]) -> list[dict]:
        questions: list[dict] = []
        for idx in range(2):
            if idx < len(guide_lines):
                source = f"docs/{certification}_guide.md"
                questions.append(
                    {
                        "question": (
                            f"According to the {certification} guide, what is true about: {guide_lines[idx]}"
                        ),
                        "source": source,
                    }
                )
            else:
                questions.append(
                    {
                        "question": (
                            f"What is an important concept from the {certification} guide?"
                        ),
                        "source": f"docs/{certification}_guide.md",
                    }
                )
        return questions

    def run(self, input_data: dict) -> dict:
        engagement_plans = input_data.get("engagement_plans", [])
        certifications = []
        for plan in engagement_plans:
            cert = plan.get("certification")
            if cert and cert not in certifications:
                certifications.append(cert)

        assessments = []
        for certification in certifications:
            guide_lines = self._load_guide_lines(certification)
            questions = self._build_questions(certification, guide_lines)
            assessments.append(
                {
                    "certification": certification,
                    "questions": questions,
                }
            )

        return {
            "agent": "AssessmentAgent",
            "assessments": assessments,
        }
