# Certification Agent System

**Submission for Microsoft Agents League — Battle #2: Reasoning Agents**
Submitted by Mrithylesh Dhanraj — B.E. Mechanical & Automation Engineering, 2nd Year 

## Overview
A multi-agent system that helps organizations manage internal certification programs —
generating personalized study plans, adapting engagement based on workload, grounded
assessments, and team-level readiness insights for managers.

## Architecture

Input (Learner topics + employee ID) → Dispatcher →
1. **Learning Path Curator** — grounded recommendations from `certification_seed.json`
2. **Study Plan Generator** — deterministic weekly schedule, models cert→skills→hours relationships
3. **Engagement Agent** — adapts reminder timing/risk using `work_activity.json`
4. **Assessment Agent** — generates grounded MCQs from `docs/*.md`, scores readiness
5. **Manager Insights** — team-level aggregation (no individual PII exposed)

This matches the official suggested architecture: a Dispatcher routes through a
sequential student-readiness subworkflow (Curator → Study Plan → Engagement), then
Assessment, then aggregated Manager Insights.

## Microsoft IQ Integration

| IQ Layer | Where Used | How |
|---|---|---|
| **Work IQ** | Engagement Agent | Uses meeting/focus hours from `work_activity.json` to flag capacity risk and recommend study windows |
| **Foundry IQ** | Assessment Agent | Generates cited, grounded MCQs strictly from approved markdown knowledge sources |
| **Fabric IQ**| Study Plan Generator | Models the semantic relationship between certification → required skills → recommended hours → weekly allocation |

## Foundry Agent Service
In addition to the local multi-agent pipeline (which uses the Foundry inference
endpoint directly for speed and reliability), a **persistent agent** is registered
via the `azure-ai-agents` SDK (`foundry_agent_demo.py`), demonstrating Foundry's
agent + thread + run model. Visible in the Azure AI Foundry portal under
**Project → Agents → AssessmentAgent-CertSystem**.

## Grounding & Reasoning Pattern
Every agent separates **grounded deterministic data** (JSON/markdown sources) from
**LLM-generated explanation**. The LLM never invents numbers, skills, or facts —
it only explains/summarizes data that's already verified. Every output includes a
`source` field pointing to the originating data file, satisfying the "cited,
grounded answers" requirement.

## Synthetic Data
All data in `data/` and `docs/` is fabricated for demonstration only
(e.g. `EMP-001`, `L-1001`, `TEAM-A`). No real names, PII, or customer data.

## Reliability
A test suite (`test_pipeline.py`) covering 65 input variations — including
unknown certifications, empty inputs, duplicates, and malformed employee IDs —
passes with **0 crashes**, all degrading gracefully with `"no_data"` /
`"unavailable"` fallbacks where grounding data is missing.

## Tech Stack
- Python 3.14
- Azure AI Foundry (GPT-4o) via `azure-ai-projects` and `azure-ai-agents` SDKs

## Setup
```bash
python -m venv .venv --without-pip
.venv\Scripts\activate
python -m ensurepip --upgrade
pip install -r requirements.txt
az login
python main.py              # run the full multi-agent pipeline
python test_pipeline.py      # run the 65-case reliability test suite
python foundry_agent_demo.py # demonstrate Foundry Agent Service integration
```

## Project Structure
```
agents/                 # 5 reasoning agents
data/                   # synthetic learner/work/cert data
docs/                   # grounded knowledge sources for assessments
shared/                 # shared Foundry client + data loader
main.py                 # runs full pipeline, prints JSON result
test_pipeline.py         # robustness test suite
foundry_agent_demo.py     # Foundry Agent Service demo
```