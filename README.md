# Kisan Copilot (किसान को-पायलट)
> **Autonomous Multi-Agent AI for Agricultural Decision Support and KCC Financial Assistance**

Academic Final-Year / Capstone Project | Architecture Specification v1.0

---

## 🌾 Overview
**Kisan Copilot** is a production-grade multi-agent agricultural intelligence and credit decision support system. It synthesizes weather forecasts, APMC wholesale mandi rates, Kisan Credit Card (KCC) debt utilization, and Pradhan Mantri Fasal Bima Yojana (PMFBY) crop insurance rules into an actionable, non-binding advisory.

The architecture combines **CrewAI** (sequential specialist reasoning) with **Google ADK** (autonomous insurance verification) communicating over **Model Context Protocol (MCP)** and the **Agent-to-Agent (A2A)** standard protocol.

---

## 🏗️ System Architecture

```
                                  [ Farmer User / Web UI ]
                                             |
                                  [ FastAPI Gateway: 8000 ]
                                             |
                   +-------------------------+-------------------------+
                   |                                                   |
           [ CrewAI Pipeline ]                                [ Google ADK Service: 8001 ]
   +---------------+---------------+                                   |
   | ProfileAgent  | WeatherAgent  |                                   |
   +---------------+---------------+                       (A2A Protocol / HTTP RPC)
   | MandiAgent    | CreditAgent   |                                   |
   +---------------+---------------+                                   |
   |        SynthesisAgent         |<----------------------------------+
   +---------------+---------------+
                   |
            (MCP Tools stdio)
   +---------------+---------------+---------------+
   | Farmer MCP    | Weather MCP   | Mandi MCP     |
   | (PostgreSQL)  | (Open-Meteo)  | (data.gov.in) |
   +---------------+---------------+---------------+
```

---

## 📁 Repository Structure

```
KisanCopilot/
|-- schemas/
|   `-- workflow_state.py     # Central Pydantic models (WorkflowState, FinalRecommendation, etc.)
|-- db/
|   |-- database.py           # Sync + Async SQLAlchemy session engines
|   |-- models.py             # ORM models (farmers, kcc_accounts, mandi_prices, pmfby_schemes)
|   `-- seed.py               # Re-seeds 5 synthetic farmer scenarios & benchmarks
|-- mcp_servers/              # Model Context Protocol stdio servers
|   |-- farmer_mcp_server.py  # Profile & KCC lookup with UUID guardrails
|   |-- weather_mcp_server.py # Open-Meteo 7-day forecast + agro-risk heuristics + Redis
|   `-- mandi_mcp_server.py   # APMC wholesale mandi prices with Redis + PostgreSQL fallback
|-- adk_agents/
|   |-- insurance_agent.py    # Google ADK Insurance Specialist (PMFBY rules & premium calculator)
|   `-- insurance_a2a_server.py # A2A server on port 8001 (Agent Card + JSON-RPC 2.0)
|-- tools/                    # CrewAI Tool wrappers
|   |-- farmer_mcp_tool.py    # FarmerProfileTool & KCCLookupTool
|   |-- weather_mcp_tool.py   # WeatherForecastTool
|   |-- mandi_mcp_tool.py     # MandiPricesTool
|   |-- insurance_a2a_tool.py # InsuranceA2ATool (HTTP JSON-RPC to port 8001)
|   `-- async_helper.py       # Thread-safe async execution bridge
|-- agents/                   # CrewAI Agent definitions
|   |-- profile_agent.py      # Agricultural records officer
|   |-- weather_agent.py      # Agro-meteorological specialist
|   |-- mandi_agent.py        # APMC market pricing analyst
|   |-- credit_agent.py       # KCC credit & debt subvention specialist
|   `-- synthesis_agent.py    # Lead agricultural extension orchestrator
|-- crews/
|   `-- kisan_crew.py         # Multi-agent sequential pipeline & state compiler
|-- observability/
|   `-- callbacks.py          # Telemetry spans, CrewAI callbacks, Langfuse wrapper
|-- security/
|   `-- guardrails.py         # UUID validation, coordinate boundaries, prompt-injection defense
|-- api/
|   |-- main.py               # FastAPI application (/api/v1/recommend, /api/v1/health)
|   `-- models.py             # HTTP request and response models
`-- tests/                    # 20 automated tests
    |-- test_mcp_servers.py       # Unit tests for the 3 MCP servers
    |-- test_a2a_communication.py # Integration tests for ADK Agent Card & JSON-RPC
    |-- test_agents.py            # CrewAI agent construction tests
    |-- test_orchestration.py     # End-to-end multi-agent pipeline tests
    `-- test_api_gateway.py       # FastAPI HTTP integration & error handling tests
```

---

## 🚀 Setup & Execution Guide

### 1. Prerequisites (WSL Ubuntu-22.04-D)
- Python 3.11+ (in `~/.venvs/kisan`)
- PostgreSQL 14 (Native service)
- Redis Server (Native service)

### 2. Start Supporting Services
In your WSL terminal:
```bash
sudo service postgresql start
sudo service redis-server start
```

### 3. Initialize & Seed Database
```bash
cd /mnt/c/Users/praba/OneDrive/Desktop/KisanCopilot
source ~/.venvs/kisan/bin/activate
export PYTHONPATH=.
python db/seed.py
```
This seeds 5 synthetic farmers:
- `11111111-1111-1111-1111-111111111111`: Ramesh Kumar (Wheat, Meerut UP, 20% KCC)
- `22222222-2222-2222-2222-222222222222`: Gurpreet Singh (Paddy, Ludhiana Punjab, 60% KCC)
- `33333333-3333-3333-3333-333333333333`: Santosh Patil (Cotton, Nagpur MH, 95% KCC - Urgent renewal!)
- `44444444-4444-4444-4444-444444444444`: Kailash Meena (Maize, Jaipur RJ, Overdue KCC)
- `55555555-5555-5555-5555-555555555555`: Bijoy Mahto (Wheat, Patna Bihar, 16% KCC)

### 4. Run Automated Test Suite
```bash
pytest -v
```
Runs 20 unit and integration tests across MCP servers, A2A protocol, agents, orchestration, and API gateways.

### 5. Running the Backend Services
**Terminal 1 — Google ADK Insurance A2A Server (Port 8001):**
```bash
source ~/.venvs/kisan/bin/activate
export PYTHONPATH=.
python adk_agents/insurance_a2a_server.py
```

**Terminal 2 — FastAPI Gateway (Port 8000):**
```bash
source ~/.venvs/kisan/bin/activate
export PYTHONPATH=.
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## 🧪 Testing the API Gateway
Once FastAPI is running, you can test it using `curl` or Swagger UI at `http://localhost:8000/docs`:

### Health Check:
```bash
curl http://localhost:8000/api/v1/health
```

### Generate Farmer Recommendation:
```bash
curl -X POST http://localhost:8000/api/v1/recommend \
  -H "Content-Type: application/json" \
  -d '{"farmer_id": "11111111-1111-1111-1111-111111111111"}'
```

---

## 🔒 Security & Safety Guarantees
- **Non-Binding Advisory**: Every response enforces `advisory_only: True`.
- **Human-In-The-Loop Flags**: Critical events (urgent KCC renewal < 15 days, severe waterlogging) mandate `requires_human_confirmation: True`.
- **Prompt Injection Defense**: Text notes are sanitized against known jailbreak patterns before model processing.
- **Parametrized Queries**: Direct SQL queries use parametrized `$1::uuid` bindings.
