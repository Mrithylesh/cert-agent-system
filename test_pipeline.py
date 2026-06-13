import random
import json
import os
import sys
from typing import Any

sys.path.insert(0, os.path.dirname(__file__))
from agents.dispatcher import Dispatcher


def check_sources(result: dict) -> dict:
    checks = {
        "learning_path_curator": False,
        "engagement_agent": False,
        "assessment_agent": False,
    }

    curator = result.get("learning_path_curator", {})
    if isinstance(curator.get("recommendations"), list):
        checks["learning_path_curator"] = all(
            isinstance(rec, dict) and "source" in rec for rec in curator.get("recommendations", [])
        )

    engagement = result.get("engagement_agent", {})
    if isinstance(engagement.get("engagement_plans"), list):
        checks["engagement_agent"] = all(
            isinstance(plan, dict) and plan.get("source") == "work_activity.json" for plan in engagement.get("engagement_plans", [])
        )

    assessment = result.get("assessment_agent", {})
    if isinstance(assessment.get("assessments"), list):
        checks["assessment_agent"] = all(
            isinstance(assess, dict)
            and isinstance(assess.get("questions"), list)
            and all(isinstance(q, dict) and q.get("source", "").startswith("docs/") for q in assess.get("questions", []))
            for assess in assessment.get("assessments", [])
        )

    return checks


def make_test_cases() -> list[tuple[list[str], str]]:
    base = [
        (["AZ-204"], "EMP-001"),
        (["AZ-400"], "EMP-001"),
        (["AZ-204", "AZ-400"], "EMP-001"),
        (["AZ-400", "AZ-204"], "EMP-001"),
        (["AZ-204"], "EMP-002"),
        (["AZ-400"], "EMP-002"),
        (["AZ-204", "AZ-400"], "EMP-002"),
        (["DP-203"], "EMP-001"),
        (["AZ-999"], "EMP-001"),
        (["SC-100", "AZ-204"], "EMP-001"),
        (["XYZ-000"], "EMP-002"),
        ([], "EMP-001"),
        ([""], "EMP-001"),
        (["AZ-204"], "EMP-999"),
        (["AZ-204"], ""),
        ([], ""),
        (["AZ-204", "AZ-204"], "EMP-001"),
        (["AZ-204", "AZ-400", "AZ-204"], "EMP-002"),
        (["az-204"], "EMP-001"),
        ([" AZ-204 "], "EMP-001"),
        (["AZ-204"], "emp-001"),
        (["AZ-204", "AZ-400", "DP-203"], "EMP-001"),
        (["AZ-204", "AZ-400", "AZ-204", "AZ-400"], "EMP-002"),
    ]

    topics = ["AZ-204", "AZ-400", "DP-203", "AZ-999", "", "az-204"]
    employees = ["EMP-001", "EMP-002", "EMP-999", "", "emp-001"]

    while len(base) < 65:
        case = (random.choices(topics, k=random.randint(1, 4)), random.choice(employees))
        if case not in base:
            base.append(case)

    return base


def run_tests():
    dispatcher = Dispatcher()
    test_cases = make_test_cases()
    results = []

    for topics, employee_id in test_cases:
        case = {"topics": topics, "employee_id": employee_id}
        try:
            output = dispatcher.route(topics, employee_id=employee_id)
            source_checks = check_sources(output)
            results.append(
                {
                    "input": case,
                    "status": "success",
                    "error": None,
                    "source_checks": source_checks,
                    "output_keys": list(output.keys()),
                }
            )
        except Exception as exc:
            results.append(
                {
                    "input": case,
                    "status": "crash",
                    "error": f"{type(exc).__name__}: {exc}",
                    "source_checks": None,
                    "output_keys": None,
                }
            )

    return results


def summarize(results: list[dict[str, Any]]):
    total = len(results)
    success = sum(1 for item in results if item["status"] == "success")
    crashes = sum(1 for item in results if item["status"] == "crash")
    degrade = total - success - crashes

    print(f"Total tests: {total}")
    print(f"Successes: {success}")
    print(f"Crashes: {crashes}")
    print(f"Other failures: {degrade}")
    print()

    if crashes > 0:
        print("Crashing cases:")
        for item in results:
            if item["status"] == "crash":
                print(json.dumps(item, indent=2))

    print("\nSample result details:")
    for item in results[:10]:
        print(json.dumps(item, indent=2))

    with open("pipeline_test_results.json", "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2)
    print("\nSaved full results to pipeline_test_results.json")


if __name__ == "__main__":
    results = run_tests()
    summarize(results)
