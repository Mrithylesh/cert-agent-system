from typing import List

from .learning_path_curator import LearningPathCurator
from .study_plan_generator import StudyPlanGenerator
from .engagement_agent import EngagementAgent
from agents.assessment_agent import AssessmentAgent
from agents.manager_insights import ManagerInsights


class Dispatcher:
    def route(self, topics: List[str], employee_id: str = "EMP-001") -> dict:
        curator = LearningPathCurator()
        study_plan = StudyPlanGenerator()
        engagement = EngagementAgent()
        assessment = AssessmentAgent()
        manager_insights = ManagerInsights()

        curator_result = curator.run({"topics": topics})
        study_plan_result = study_plan.run(curator_result)
        engagement_result = engagement.run(
            {"study_plans": study_plan_result.get("study_plans", []), "employee_id": employee_id}
        )
        assessment_result = assessment.run(engagement_result)
        manager_insights_result = manager_insights.run({})

        return {
            "learning_path_curator": curator_result,
            "study_plan_generator": study_plan_result,
            "engagement_agent": engagement_result,
            "assessment_agent": assessment_result,
            "manager_insights": manager_insights_result,
        }