import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Ensure the cert-agent-system package directory is importable when running from project root.
PROJECT_ROOT = Path(__file__).resolve().parent
CERT_AGENT_SYSTEM_PATH = PROJECT_ROOT / "cert-agent-system"
if str(CERT_AGENT_SYSTEM_PATH) not in sys.path:
    sys.path.insert(0, str(CERT_AGENT_SYSTEM_PATH))

from agents.dispatcher import Dispatcher

app = FastAPI(title="Cert Agent Pipeline API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PipelineRequest(BaseModel):
    topics: list[str]
    employee_id: str = "EMP-001"


@app.get("/")
def health_check():
    return {"status": "ok", "message": "Cert Agent Pipeline API"}


@app.post("/run-pipeline")
def run_pipeline(request: PipelineRequest):
    dispatcher = Dispatcher()
    result = dispatcher.route(request.topics, request.employee_id)
    return result


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
