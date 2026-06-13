import json
import math
import os
from typing import Any

from shared.azure_client import get_chat_client


WEEKLY_PACE = 5


class StudyPlanGenerator:
    def __init__(self):
        try:
            self.client = get_chat_client()
        except Exception:
            self.client = None

    def _distribute_hours(self, total_hours: int, weeks: int) -> list[int]:
        base_hours = total_hours // weeks
        remainder = total_hours % weeks
        return [base_hours + (1 if i < remainder else 0) for i in range(weeks)]

    def _deterministic_focus_skills(self, skills: list[str], weeks: int) -> list[list[str]]:
        focus_lists: list[list[str]] = []
        for week in range(weeks):
            first_skill = skills[week % len(skills)]
            second_skill = skills[(week + 1) % len(skills)] if len(skills) > 1 else None
            if len(skills) == 1:
                focus = [first_skill]
            elif week % 2 == 0:
                focus = [first_skill, second_skill]
            else:
                focus = [first_skill]
            focus_lists.append([skill for skill in focus if skill])
        return focus_lists

    def _choose_focus_skills_with_llm(self, certification_id: str, skills: list[str], weeks: int) -> list[list[str]]:
        if not skills:
            return []

        prompt = (
            "You are only allowed to choose focus skills from the exact list below. "
            "Do not invent any new skills. Return only valid JSON with a top-level array named `weekly_focus`. "
            "Each element must have `week` and `focus_skills` fields. Use 1-2 skills per week.\n\n"
            f"Certification: {certification_id}\n"
            f"Available skills: {', '.join(skills)}\n"
            f"Weeks: {weeks}\n\n"
            "Example output format:\n"
            "{\"weekly_focus\": [{\"week\": 1, \"focus_skills\": [\"API Development\"]}, ...]}"
        )
        if not self.client:
            return self._deterministic_focus_skills(skills, weeks)

        try:
            response = self.client.chat.completions.create(
                model=os.environ["AZURE_AI_MODEL_DEPLOYMENT"],
                messages=[
                    {"role": "system", "content": "Choose from only the supplied skills."},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=200,
            )
            content = response.choices[0].message.content.strip()
            parsed = json.loads(content)
            weekly_focus = parsed.get("weekly_focus")
            if not isinstance(weekly_focus, list):
                raise ValueError("Invalid weekly_focus format")
            focus_lists: list[list[str]] = []
            for entry in weekly_focus:
                if not isinstance(entry, dict):
                    raise ValueError("Invalid weekly_focus entry")
                focus = entry.get("focus_skills")
                if not isinstance(focus, list):
                    raise ValueError("Invalid focus_skills")
                focus_lists.append([skill for skill in focus if skill in skills])
            if len(focus_lists) == weeks and all(focus_lists):
                return focus_lists
        except Exception:
            pass
        return self._deterministic_focus_skills(skills, weeks)

    def _build_weekly_plan(self, cert_id: str, skills: list[str], total_hours: int) -> tuple[list[dict[str, Any]], int]:
        weeks = math.ceil(total_hours / WEEKLY_PACE) if total_hours > 0 else 0
        if weeks == 0:
            return [], 0

        hours_distribution = self._distribute_hours(total_hours, weeks)
        focus_lists = self._choose_focus_skills_with_llm(cert_id, skills, weeks)

        return [
            {
                "week": i + 1,
                "hours": hours_distribution[i],
                "focus_skills": focus_lists[i],
            }
            for i in range(weeks)
        ], weeks

    def run(self, input_data: dict) -> dict:
        recommendations = input_data.get("recommendations", [])
        study_plans = []

        for rec in recommendations:
            cert_id = rec.get("id")
            skills = rec.get("skills", [])
            total_hours = rec.get("recommended_hours", 0)

            if not skills:
                study_plans.append(
                    {
                        "certification": cert_id,
                        "note": "skipped - no grounded skill data",
                    }
                )
                continue

            weekly_plan, estimated_weeks = self._build_weekly_plan(cert_id, skills, total_hours)
            study_plans.append(
                {
                    "certification": cert_id,
                    "total_hours": total_hours,
                    "estimated_weeks": estimated_weeks,
                    "weekly_plan": weekly_plan,
                }
            )

        return {
            "agent": "StudyPlanGenerator",
            "study_plans": study_plans,
        }
