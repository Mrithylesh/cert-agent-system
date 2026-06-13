import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential
from azure.ai.agents import AgentsClient
import azure.ai.agents.models as m

ROOT_DIR = Path(__file__).resolve().parent
sys.path.append(str(ROOT_DIR / "cert-agent-system"))
from agents.dispatcher import Dispatcher

load_dotenv()

ENDPOINT_ENV = "AZURE_AI_PROJECT_ENDPOINT"
MODEL_ENV = "AZURE_AI_MODEL_DEPLOYMENT"
AGENT_NAME = "CertSystemOrchestrator"
DEFAULT_EMPLOYEE_ID = "EMP-001"
POLL_INTERVAL_SECONDS = 1


def get_agents_client() -> AgentsClient:
    endpoint = os.environ.get(ENDPOINT_ENV)
    if not endpoint:
        raise EnvironmentError(f"{ENDPOINT_ENV} is not configured")
    return AgentsClient(endpoint=endpoint, credential=DefaultAzureCredential())


def get_or_create_agent(client: AgentsClient) -> m.Agent:
    model = os.environ.get(MODEL_ENV)
    if not model:
        raise EnvironmentError(f"{MODEL_ENV} is not configured")

    for agent in client.list_agents():
        if getattr(agent, "name", None) == AGENT_NAME:
            return agent

    function_tool = m.FunctionToolDefinition(
        function=m.FunctionDefinition(
            name="run_certification_pipeline",
            description=(
                "Runs the certification learning pipeline: returns study plan, engagement risk, "
                "assessment questions, and team insights for given certification topics and employee ID."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "topics": {
                        "type": "array",
                        "description": "Certification topics or exam IDs to generate study recommendations for.",
                        "items": {"type": "string"},
                    },
                    "employee_id": {
                        "type": "string",
                        "description": "Employee identifier for the certification learning pipeline.",
                    },
                },
                "required": ["topics"],
                "additionalProperties": False,
            },
        )
    )

    instructions = (
        "You are a helpful assistant for an enterprise certification learning platform. "
        "When a user mentions wanting to study or asks about a certification (e.g. AZ-204, AZ-400), "
        "call run_certification_pipeline with the certification IDs mentioned and employee_id "
        "(default 'EMP-001' if not specified). Then summarize the results conversationally: "
        "study plan, engagement/risk notes, sample assessment questions, and team readiness insights. "
        "Be concise and friendly."
    )

    return client.create_agent(
        model=model,
        name=AGENT_NAME,
        description="Enterprise certification learning assistant agent.",
        instructions=instructions,
        tools=[function_tool],
    )


def create_thread_run(client: AgentsClient, agent: m.Agent, user_input: str) -> m.ThreadRun:
    thread = client.threads.create(body=m.AgentThreadCreationOptions())
    return client.runs.create(
        thread_id=thread.id,
        agent_id=agent.id,
        additional_messages=[m.ThreadMessageOptions(role="user", content=user_input)],
        tool_choice=m.AgentsToolChoiceOptionMode.AUTO,
    )


def parse_required_action(run: m.ThreadRun) -> list[tuple[str, list[str], str]] | None:
    required_action = getattr(run, "required_action", None)
    if not required_action:
        return None

    if getattr(required_action, "type", None) == "function":
        tool_calls = [required_action]
    elif getattr(required_action, "type", None) == "submit_tool_outputs":
        submit_tool_outputs_action = getattr(required_action, "submit_tool_outputs", None)
        tool_calls = getattr(submit_tool_outputs_action, "tool_calls", None) or []
    else:
        return None

    parsed_calls: list[tuple[str, list[str], str]] = []
    for tool_call in tool_calls:
        if getattr(tool_call, "type", None) != "function":
            continue

        function_details = getattr(tool_call, "function", None)
        if not function_details or getattr(function_details, "name", None) != "run_certification_pipeline":
            continue

        arguments = getattr(function_details, "arguments", None)
        if isinstance(arguments, str):
            arguments = json.loads(arguments)

        if not isinstance(arguments, dict):
            raise ValueError("Tool call arguments were not a JSON object")

        topics = arguments.get("topics") or []
        if isinstance(topics, str):
            topics = [topics]
        if not isinstance(topics, list):
            raise ValueError("Tool call topics must be a list")

        employee_id = arguments.get("employee_id") or DEFAULT_EMPLOYEE_ID
        tool_call_id = getattr(tool_call, "id", None)
        if not tool_call_id:
            raise ValueError("Tool call is missing an id")

        parsed_calls.append((tool_call_id, topics, employee_id))

    return parsed_calls if parsed_calls else None


def submit_tool_outputs(client: AgentsClient, run: m.ThreadRun, outputs: list[tuple[str, dict]]) -> m.ThreadRun:
    if not outputs:
        raise RuntimeError("No pending tool outputs to submit")

    tool_outputs = [m.ToolOutput(tool_call_id=tool_call_id, output=json.dumps(output)) for tool_call_id, output in outputs]
    return client.runs.submit_tool_outputs(
        thread_id=run.thread_id,
        run_id=run.id,
        tool_outputs=tool_outputs,
    )


def wait_for_complete_run(client: AgentsClient, run: m.ThreadRun) -> m.ThreadRun:
    while True:
        if run.status in ("completed", "failed", "cancelled", "expired"):
            return run

        if run.status == "requires_action":
            parsed_calls = parse_required_action(run)
            if not parsed_calls:
                raise RuntimeError("Unexpected required action without a supported tool call")

            outputs = []
            for tool_call_id, topics, employee_id in parsed_calls:
                pipeline_result = Dispatcher().route(topics, employee_id=employee_id)
                outputs.append((tool_call_id, pipeline_result))

            run = submit_tool_outputs(client, run, outputs)
            continue

        time.sleep(POLL_INTERVAL_SECONDS)
        run = client.runs.get(thread_id=run.thread_id, run_id=run.id)


def get_final_assistant_text(client: AgentsClient, run: m.ThreadRun) -> str:
    message_content = client.messages.get_last_message_text_by_role(run.thread_id, role="assistant")
    if message_content is None or getattr(message_content, "text", None) is None:
        return "Agent completed the run but did not return a final assistant message."
    return getattr(message_content.text, "value", "").strip()


def main() -> None:
    client = get_agents_client()
    agent = get_or_create_agent(client)
    print(
        "CertSystemOrchestrator ready. Try: 'I want to study AZ-204 and AZ-400'. Type 'quit' to exit."
    )

    try:
        while True:
            user_input = input("You: ").strip()
            if not user_input:
                continue
            if user_input.lower() in {"quit", "exit"}:
                print("Exiting.")
                break

            run = create_thread_run(client, agent, user_input)
            run = wait_for_complete_run(client, run)
            print(get_final_assistant_text(client, run))

    except KeyboardInterrupt:
        print("\nExiting.")


if __name__ == "__main__":
    main()
