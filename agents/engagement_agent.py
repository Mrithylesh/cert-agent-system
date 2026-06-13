import json
import os

from shared.azure_client import get_chat_client
from shared.data_loader import load_json_file


class EngagementAgent:
    def __init__(self):
        try:
            self.client = get_chat_client()
        except Exception:
            self.client = None

        self.work_data = load_json_file("data/work_activity.json", []) or []

    def _build_reasoning(self, employee: dict) -> str:
        meeting_hours = employee["meeting_hours_per_week"]
        focus_hours = employee["focus_hours_per_week"]
        prompt = (
            "Write exactly one short sentence explaining the employee's learning capacity risk. "
            "Use the exact values provided and do not invent other numbers. "
            "Mention both meeting_hours_per_week and focus_hours_per_week explicitly.\n\n"
            f"Employee ID: {employee['employee_id']}\n"
            f"meeting_hours_per_week: {meeting_hours}\n"
            f"focus_hours_per_week: {focus_hours}\n"
            f"preferred_learning_slot: {employee['preferred_learning_slot']}\n"
            "If meeting_hours_per_week is greater than 20 and focus_hours_per_week is less than 12, say that the employee is capacity-constrained. "
            "Otherwise say the employee is on-track."
        )

        if not self.client:
            return "unavailable"

        try:
            response = self.client.chat.completions.create(
                model=os.environ["AZURE_AI_MODEL_DEPLOYMENT"],
                messages=[
                    {"role": "system", "content": "Use only the supplied values and mention them explicitly."},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=80,
            )
            return response.choices[0].message.content.strip()
        except Exception:
            return "unavailable"

    def run(self, input_data: dict) -> dict:
        employee_id = input_data.get("employee_id", "EMP-001")
        study_plans = input_data.get("study_plans", [])
        employee = next(
            (record for record in self.work_data if record.get("employee_id") == employee_id),
            None,
        )

        if employee is None:
            return {
                "agent": "EngagementAgent",
                "engagement_plans": [],
                "note": f"no grounded work data available for employee {employee_id}",
            }

        meeting_hours = employee.get("meeting_hours_per_week", 0)
        focus_hours = employee.get("focus_hours_per_week", 0)
        suggested_slot = employee.get("preferred_learning_slot")
        risk_flag = (
            "capacity-constrained"
            if meeting_hours > 20 and focus_hours < 12
            else "on-track"
        )

        engagement_plans = []
        for plan in study_plans:
            engagement_plans.append(
                {
                    "employee_id": employee_id,
                    "certification": plan.get("certification"),
                    "risk_flag": risk_flag,
                    "suggested_slot": suggested_slot,
                    "reasoning": self._build_reasoning(employee),
                    "source": "work_activity.json",
                }
            )

        return {
            "agent": "EngagementAgent",
            "engagement_plans": engagement_plans,
        }
