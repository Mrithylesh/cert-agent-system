import os
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

load_dotenv()

_chat_client = None


def get_chat_client():
    """Create and return a cached OpenAI chat client."""
    global _chat_client
    if _chat_client is not None:
        return _chat_client

    endpoint = os.environ.get("AZURE_AI_PROJECT_ENDPOINT")
    if not endpoint:
        raise EnvironmentError("AZURE_AI_PROJECT_ENDPOINT is not configured")

    client = AIProjectClient(
        endpoint=endpoint,
        credential=DefaultAzureCredential(),
    )
    _chat_client = client.get_openai_client()
    return _chat_client
