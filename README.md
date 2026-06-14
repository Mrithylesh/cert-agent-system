# Certification Agent System

**Submission for Microsoft Agents League — Battle #2: Reasoning Agents**
Submitted by Mrithylesh Dhanraj — B.E. Mechanical & Automation Engineering, 2nd Year

# Demo Video : https://youtu.be/SClQ7vAiwfQ

## Overview

A multi-agent system that helps organizations manage internal certification programs — generating personalized study plans, adapting engagement based on workload, grounded assessments, and team-level readiness insights for managers.

## Architecture

Input (Learner topics + employee ID) → Dispatcher →

1. **Learning Path Curator** — grounded recommendations from `certification_seed.json`
2. **Study Plan Generator** — deterministic weekly schedule, models cert→skills→hours relationships
3. **Engagement Agent** — adapts reminder timing/risk using `work_activity.json`
4. **Assessment Agent** — generates grounded MCQs from `docs/*.md`, scores readiness
5. **Manager Insights** — team-level aggregation (no individual PII exposed)

This matches the official suggested architecture: a Dispatcher routes through a sequential student-readiness subworkflow (Curator → Study Plan → Engagement), then Assessment, then aggregated Manager Insights.

## Microsoft IQ Integration

| IQ Layer | Where Used | How |
|---|---|---|
| **Work IQ** | Engagement Agent | Uses meeting/focus hours from `work_activity.json` to flag capacity risk and recommend study windows |
| **Foundry IQ** | Assessment Agent | Generates cited, grounded MCQs strictly from approved markdown knowledge sources |
| **Fabric IQ** | Study Plan Generator | Models the semantic relationship between certification → required skills → recommended hours → weekly allocation |

## Foundry Agent Service + Live Chat Demo

A persistent Foundry Agent (**CertSystemOrchestrator**) is registered via the `azure-ai-agents` SDK and configured with an **OpenAPI tool** (`run_certification_pipeline_api`) pointing to a FastAPI server (`api_server.py`) that wraps the existing `Dispatcher.route()` pipeline.

You can chat directly with this agent in the **Azure AI Foundry Playground** — e.g. "I want to study AZ-204 and AZ-400" — and it calls the live pipeline and responds conversationally with study plans, engagement risk, assessment questions, and team insights.

Additionally, `foundry_chat.py` provides a local terminal-based chat loop using the same orchestration pattern via function calling.

**To reproduce the live Foundry demo:**

1. Run `python api_server.py`
2. Run `ngrok http 8000` and copy the forwarding URL
3. Update the OpenAPI tool's server URL in the Foundry portal under Project → Agents → CertSystemOrchestrator → Tools
4. Chat in the Playground

(Note: the ngrok URL is temporary and changes on restart.)

## Grounding & Reasoning Pattern

Every agent separates **grounded deterministic data** (JSON/markdown sources) from **LLM-generated explanation**. The LLM never invents numbers, skills, or facts — it only explains/summarizes data that's already verified. Every output includes a `source` field pointing to the originating data file, satisfying the "cited, grounded answers" requirement.

## Synthetic Data

All data in `data/` and `docs/` is fabricated for demonstration only (e.g. `EMP-001`, `L-1001`, `TEAM-A`). No real names, PII, or customer data.

## Reliability

A test suite (`test_pipeline.py`) covering 65 input variations — including unknown certifications, empty inputs, duplicates, and malformed employee IDs — passes with **0 crashes**, all degrading gracefully with `"no_data"` / `"unavailable"` fallbacks where grounding data is missing.

## Tech Stack

- Python 3.14
- Azure AI Foundry (GPT-4o) via `azure-ai-projects` and `azure-ai-agents` SDKs
- FastAPI + ngrok (for live Foundry tool integration)

## Setup

```bash
python -m venv .venv --without-pip
.venv\Scripts\activate
python -m ensurepip --upgrade
pip install -r requirements.txt
az login

python main.py                # run the full multi-agent pipeline
python test_pipeline.py       # run the 65-case reliability test suite
python foundry_chat.py        # chat via local terminal (function-calling)
python api_server.py          # start API server for Foundry OpenAPI tool integration
```

## Project Structure

```
agents/                 # 5 reasoning agents
data/                   # synthetic learner/work/cert data
docs/                   # grounded knowledge sources for assessments
shared/                 # shared Foundry client + data loader
main.py                 # runs full pipeline, prints JSON result
test_pipeline.py        # robustness test suite (65 cases)
foundry_chat.py         # local terminal chat via function calling
api_server.py           # FastAPI wrapper for Foundry OpenAPI tool
```
