# Kisan Copilot: Complete Implementation Guide & Technical Architecture

> **Document Version:** 1.0.0  
> **Target Audience:** Academic Evaluators, Project Mentors, and Engineering Students  
> **Project Scope:** Autonomous Multi-Agent AI for Agricultural Decision Support and Kisan Credit Card (KCC) Financial Assistance  
> **Author/Maintainer:** Kisan Copilot Development Team  
> **Date of Audit:** October 2026  

---

## Table of Contents
1. [Project Overview and Objectives](#1-project-overview-and-objectives)
2. [Actual Implementation Status and Project Boundaries](#2-actual-implementation-status-and-project-boundaries)
3. [Verified Repository Structure & File-by-File Responsibility Map](#3-verified-repository-structure--file-by-file-responsibility-map)
4. [System Architecture & Multi-Agent Collaboration Topology](#4-system-architecture--multi-agent-collaboration-topology)
5. [Database Schema, ORM Models & Data Flow](#5-database-schema-orm-models--data-flow)
6. [Pydantic Contracts & Shared Workflow State](#6-pydantic-contracts--shared-workflow-state)
7. [MCP (Model Context Protocol) Server & Tool Architecture](#7-mcp-model-context-protocol-server--tool-architecture)
8. [CrewAI Agent Architecture & Sequential Orchestration](#8-crewai-agent-architecture--sequential-orchestration)
9. [Google ADK Insurance Specialist & A2A Communication Protocol](#9-google-adk-insurance-specialist--a2a-communication-protocol)
10. [FastAPI Gateway & API Contract](#10-fastapi-gateway--api-contract)
11. [Security Guardrails, Telemetry, and Observability](#11-security-guardrails-telemetry-and-observability)
12. [Dependency & Environment Configuration](#12-dependency--environment-configuration)
13. [Testing Strategy, Verified Test Results & Limitations](#13-testing-strategy-verified-test-results--limitations)
14. [External Integrations, Credential Requirements & Data Provenance](#14-external-integrations-credential-requirements--data-provenance)
15. [Current Implementation Gaps & Technical Risks](#15-current-implementation-gaps--technical-risks)
16. [Remaining Project Roadmap (Prioritized)](#16-remaining-project-roadmap-prioritized)
17. [Troubleshooting Reference](#17-troubleshooting-reference)
18. [Viva Defense Guide: Architectural Decisions & FAQ](#18-viva-defense-guide-architectural-decisions--faq)

---

## 1. Project Overview and Objectives

**Kisan Copilot** is an enterprise-grade, agentic AI advisory system designed to solve the acute information fragmentation faced by small and marginal farmers across India (representing over 86% of Indian operational landholdings). 

In traditional Indian agriculture:
1. **Agronomic advice** is disconnected from meteorological forecasts (leading to pesticide wash-off during unpredicted rains or crop burning from improper fertilizer timing).
2. **Market intelligence** is opaque; farmers sell at distress prices to local intermediaries because they lack regional APMC mandi comparison data adjusted for logistics.
3. **Institutional credit (KCC)** and **crop insurance (PMFBY)** operate in silos. Farmers frequently miss mandatory 72-hour localized disaster reporting windows or default on annual 3% prompt repayment interest subventions (raising effective borrowing rates from 4% to 7%–11.5%).

### Core Engineering Objectives
- **Multi-Agent Specialization**: Distribute domain reasoning across autonomous specialist agents rather than relying on a monolithic prompt.
- **Model Context Protocol (MCP)**: Provide typed, safe, and isolated data ingestion for farmer demographics, meteorology, and wholesale mandi prices.
- **Agent-to-Agent (A2A) Cross-Framework Protocol**: Implement standards-compliant HTTP A2A communication connecting CrewAI specialists with a separately deployed Google ADK Insurance agent over JSON-RPC 2.0 with Agent Card discovery.
- **Strict Guardrails & Determinism**: Enforce hardcoded safety constraints (`advisory_only: True`), Indian territorial coordinate boundaries, vetted crop catalogs, and prompt-injection defenses.
- **Dual Execution Engine**: Support both live LLM-driven collaborative reasoning (via Groq Cloud `llama-3.1-8b-instant`) and deterministic rule-synthesized pipeline execution for zero-latency, offline testing and verification.

---

## 2. Actual Implementation Status and Project Boundaries

The following matrix documents the **verified factual state** of every project subsystem:

| Subsystem | Implemented Status | Verification Evidence | Operational Mode |
|:---|:---|:---|:---|
| **Pydantic Data Contracts** | **100% Complete** | `schemas/workflow_state.py` | Real, typed Pydantic v2 |
| **Relational Database** | **100% Complete** | 6 PostgreSQL tables in `kisan_db` | Real local PostgreSQL 14 |
| **Synthetic Seed Data** | **100% Complete** | 5 seeded farmer profiles, KCCs, PMFBY schemes, mandi rates | Real database records |
| **Redis Cache** | **100% Complete** | Tested keys in Redis DB 0 | Real local Redis 6.0 |
| **MCP Servers (3)** | **100% Complete** | `farmer_mcp_server`, `weather_mcp_server`, `mandi_mcp_server` | Real stdio MCP + in-process tool bridge |
| **Google ADK Insurance Agent** | **100% Complete** | `adk_agents/insurance_agent.py` | Real business logic querying PMFBY DB |
| **A2A HTTP Microservice** | **100% Complete** | `adk_agents/insurance_a2a_server.py` (Port 8001) | Real JSON-RPC 2.0 + `/.well-known/agent.json` |
| **A2A Client Tool Wrapper** | **100% Complete** | `tools/insurance_a2a_tool.py` | Real HTTP POST with in-process fallback |
| **CrewAI Specialist Agents (5)**| **100% Complete** | Profile, Weather, Mandi, Credit, Synthesis | Real CrewAI `Agent` declarations |
| **Orchestration Pipeline** | **100% Complete** | `crews/kisan_crew.py` (`execute_workflow` & `build_crew`) | Real deterministic runner + Crew builder |
| **Safety Guardrails** | **100% Complete** | `security/guardrails.py` | Regex injection filter + Lat/Lon boundaries |
| **Observability Spans** | **100% Complete** | `observability/callbacks.py` | `WorkflowTelemetry` span recording |
| **Langfuse Integration** | **Ready (Unverified)**| Wrapper configured; requires user credentials | Local structured logger fallback |
| **Groq LLM Integration** | **Ready (Unverified)**| Configured in `agents/llm_config.py`; requires API key | Isolated; tests run without credentials |
| **FastAPI Gateway** | **100% Complete** | `api/main.py` (`/api/v1/health`, `/api/v1/recommend`) | Real FastAPI + Starlette TestClient |
| **Automated Test Suite** | **100% Complete** | 20 passing tests across 5 test suites | 100% pass rate in pytest 9.0.2 |
| **React Frontend** | **Not Started** | Deferred by project roadmap | Next development phase |
| **12-Scenario CSV Benchmark**| **Not Started** | Evaluation matrix planned; deferred | Future benchmark phase |

---

## 3. Verified Repository Structure & File-by-File Responsibility Map

```text
C:\Users\praba\OneDrive\Desktop\KisanCopilot\
├── .env.example                     # Environment template with credentials documentation
├── .gitignore                       # Git ignore list (excludes .env, *.pyc, caches)
├── pyproject.toml                   # Project metadata, dependencies, and build specs
├── README.md                        # Quickstart documentation
├── Kisan_Copilot_Synopsis.pdf       # Academic project synopsis document
│
├── schemas/                         # Pydantic v2 data contracts
│   ├── __init__.py                  # Schema package exports
│   └── workflow_state.py            # Central typed contracts (FarmerProfile, WorkflowState, etc.)
│
├── db/                              # Relational database layer
│   ├── __init__.py                  # Database package exports
│   ├── database.py                  # Sync (psycopg2) and Async (asyncpg) SQLAlchemy 2.0 engines
│   ├── models.py                    # SQLAlchemy ORM models (Farmer, KCCAccount, MandiPrice, etc.)
│   └── seed.py                      # Database initialization and 5 synthetic scenarios
│
├── scripts/                         # Maintenance and utility scripts
│   └── reset_db.py                  # Standalone runner for db/seed.py
│
├── mcp_servers/                     # Standalone Model Context Protocol (MCP) servers
│   ├── farmer_mcp_server.py         # MCP Tool: Farmer Profile and KCC database lookup
│   ├── weather_mcp_server.py        # MCP Tool: Open-Meteo 7-day forecast with Redis caching
│   └── mandi_mcp_server.py          # MCP Tool: APMC Mandi rates with Redis and DB fallback
│
├── tools/                           # CrewAI BaseTool integration bridges
│   ├── async_helper.py              # Thread-safe async-to-sync runner (avoids event loop deadlocks)
│   ├── farmer_mcp_tool.py           # CrewAI wrappers: FarmerProfileTool, KCCLookupTool
│   ├── weather_mcp_tool.py          # CrewAI wrapper: WeatherForecastTool
│   ├── mandi_mcp_tool.py            # CrewAI wrapper: MandiPricesTool
│   └── insurance_a2a_tool.py        # CrewAI wrapper: InsuranceA2ATool (HTTP client to Port 8001)
│
├── agents/                          # CrewAI specialist agent declarations
│   ├── llm_config.py                # Centralized LLM factory (Groq Cloud llama-3.1-8b-instant)
│   ├── profile_agent.py             # Specialist 1: Farmer Profile & Landholding
│   ├── weather_agent.py             # Specialist 2: Agro-Meteorological Advisory
│   ├── mandi_agent.py               # Specialist 3: APMC Wholesale Market Analysis
│   ├── credit_agent.py              # Specialist 4: KCC Limits & Interest Subvention
│   └── synthesis_agent.py           # Specialist 5: Decision Compilation & Conflict Resolution
│
├── adk_agents/                      # Standalone Google ADK microservice
│   ├── insurance_agent.py           # PMFBY insurance logic and farm premium calculations
│   └── insurance_a2a_server.py      # HTTP A2A Microservice (JSON-RPC 2.0 on port 8001)
│
├── crews/                           # Multi-agent crew orchestration
│   └── kisan_crew.py                # KisanCrew: CrewAI definition & deterministic workflow runner
│
├── security/                        # System protection & input sanitization
│   └── guardrails.py                # Regex injection filter, UUID checks, Indian lat/lon boundary
│
├── observability/                   # Tracing and execution logging
│   └── callbacks.py                 # WorkflowTelemetry span tracker, CrewAI callbacks, Langfuse client
│
├── api/                             # FastAPI gateway service
│   ├── models.py                    # API request and response schemas
│   └── main.py                      # FastAPI entrypoint, CORS, health check, /api/v1/recommend
│
└── tests/                           # Automated pytest verification suite
    ├── test_mcp_servers.py          # 6 tests: MCP tool handlers, UUID rejection, caching
    ├── test_a2a_communication.py    # 4 tests: A2A Agent Card, JSON-RPC 2.0, crop guardrails
    ├── test_agents.py               # 1 test: CrewAI agent instantiation and tool bindings
    ├── test_orchestration.py        # 4 tests: End-to-end pipeline, urgent KCC, error fallbacks
    └── test_api_gateway.py          # 5 tests: Health endpoint, 200 OK, 400 Bad UUID, 400 Injection, 404
```

---

## 4. System Architecture & Multi-Agent Collaboration Topology

Kisan Copilot uses a **hub-and-spoke multi-agent topology** orchestrated sequentially. The system bridges two agent frameworks:
1. **CrewAI**: Used for agricultural reasoning, credit evaluation, and synthesis.
2. **Google ADK (Agent Development Kit)**: Used for specialized crop insurance verification, isolated as an autonomous microservice.

```mermaid
flowchart TD
    Client["Client / Postman / React UI"] -->|HTTP POST /api/v1/recommend| Gateway["FastAPI Gateway (Port 8000)"]
    
    subgraph Security_Boundary ["Security & Guardrail Layer"]
        Gateway --> G1["UUID Format Validator"]
        G1 --> G2["Prompt Injection Filter"]
        G2 --> G3["Indian Coordinate Bounding Box"]
    end
    
    subgraph Orchestration_Engine ["KisanCrew Orchestrator"]
        G3 --> Runner["KisanCrew.execute_workflow()"]
        Runner --> State["WorkflowState (Typed Pydantic)"]
        
        State --> Ag1["1. ProfileAgent"]
        Ag1 --> Ag2["2. WeatherAgent"]
        Ag2 --> Ag3["3. MandiAgent"]
        Ag3 --> Ag4["4. CreditAgent"]
        Ag4 --> Ag5["5. SynthesisAgent"]
    end
    
    subgraph MCP_Layer ["Model Context Protocol (MCP)"]
        Ag1 -->|In-Process Tool Call| MCP1["Farmer MCP Server"]
        Ag2 -->|In-Process Tool Call| MCP2["Weather MCP Server"]
        Ag3 -->|In-Process Tool Call| MCP3["Mandi MCP Server"]
        
        MCP1 --> DB[(PostgreSQL: farmers, kcc)]
        MCP2 --> Redis[(Redis Cache)]
        MCP2 --> OpenMeteo["Open-Meteo Weather API"]
        MCP3 --> Redis
        MCP3 --> DB[(PostgreSQL: mandi_prices)]
        MCP3 -.-> DataGov["Data.gov.in Agmarknet API"]
    end
    
    subgraph A2A_Boundary ["Agent-to-Agent (A2A) Microservice"]
        Ag5 -->|HTTP JSON-RPC 2.0 (Port 8001)| A2AServer["ADK Insurance A2A Server"]
        A2AServer -->|Discovery| AgentCard["/.well-known/agent.json"]
        A2AServer --> ADKAgent["Google ADK Insurance Agent"]
        ADKAgent --> DB[(PostgreSQL: pmfby_schemes)]
    end
    
    subgraph Observability_Layer ["Telemetry & Observability"]
        Runner --> Telemetry["WorkflowTelemetry"]
        Telemetry --> Spans["Step Timings & I/O Spans"]
        Telemetry -.-> LangfuseCloud["Langfuse Cloud (Optional)"]
    end
    
    Ag5 -->|Priority Compilation| FinalRec["FinalRecommendation (advisory_only: True)"]
    FinalRec --> Gateway
    Gateway --> Client
```

---

## 5. Database Schema, ORM Models & Data Flow

The relational database is **PostgreSQL 14** running on localhost port 5432 with database `kisan_db`. All models inherit from `sqlalchemy.orm.DeclarativeBase` defined in `db/database.py`.

### Database Tables Specification

```mermaid
erDiagram
    FARMERS ||--o{ KCC_ACCOUNTS : "has"
    KCC_ACCOUNTS ||--o{ REPAYMENTS : "records"
    
    FARMERS {
        uuid farmer_id PK
        varchar name
        varchar village
        varchar district
        varchar state
        numeric lat
        numeric lon
        numeric land_area_ha
        varchar primary_crop
        varchar secondary_crop
        varchar soil_type
        varchar irrigation_type
        timestamptz created_at
    }
    
    KCC_ACCOUNTS {
        uuid kcc_id PK
        uuid farmer_id FK
        varchar account_number UK
        varchar bank_name
        numeric sanctioned_limit
        numeric outstanding
        numeric interest_rate_pct
        date renewal_due_date
        integer overdue_days
        varchar collateral_type
        timestamptz created_at
    }
    
    REPAYMENTS {
        uuid repayment_id PK
        uuid kcc_id FK
        numeric amount
        date payment_date
        boolean on_time
    }
    
    MANDI_PRICES {
        uuid price_id PK
        varchar state
        varchar district
        varchar market
        varchar commodity
        numeric min_price
        numeric max_price
        numeric modal_price
        date arrival_date
        varchar data_source
        timestamptz fetched_at
    }
    
    PMFBY_SCHEMES {
        uuid scheme_id PK
        varchar state
        varchar crop
        varchar season
        numeric premium_pct
        numeric sum_insured_per_ha
        varchar notification_year
        varchar data_source
    }
    
    AUDIT_RUNS {
        uuid run_id PK
        uuid farmer_id
        timestamptz started_at
        timestamptz completed_at
        varchar status
        varchar model_used
        integer total_tokens
        numeric execution_sec
    }
```

### Verified Synthetic Farmer Scenarios

The database is seeded with 5 fixed scenarios representing real-world Indian agricultural realities:

1. **Ramesh Kumar** (`11111111-1111-1111-1111-111111111111`):
   - **Location:** Daurala, Meerut, Uttar Pradesh (`28.98°N, 77.71°E`).
   - **Holding:** 1.5 hectares (Small farmer), Alluvial soil, Tube well irrigation.
   - **Crops:** Primary Wheat, Secondary Sugarcane.
   - **Credit:** SBI KCC, Limit ₹1,50,000, Outstanding ₹30,000 (20% utilization). Renewal in 120 days (`renewal_urgency: OK`).
   - **Scenario Purpose:** Baseline happy path; demonstrates standard agronomic and credit guidance.

2. **Gurpreet Singh** (`22222222-2222-2222-2222-222222222222`):
   - **Location:** Samrala, Ludhiana, Punjab (`30.90°N, 75.86°E`).
   - **Holding:** 2.2 hectares (Medium farmer), Canal + tube well.
   - **Crops:** Primary Paddy, Secondary Wheat.
   - **Credit:** PNB KCC, Limit ₹2,50,000, Outstanding ₹1,50,000 (60% utilization). Renewal in 45 days (`renewal_urgency: UPCOMING`).

3. **Santosh Patil** (`33333333-3333-3333-3333-333333333333`):
   - **Location:** Kalmeshwar, Nagpur, Maharashtra (`21.15°N, 79.09°E`).
   - **Holding:** 1.8 hectares, Black Cotton Soil, Rainfed.
   - **Crops:** Primary Cotton, Secondary Soybean.
   - **Credit:** Bank of Maharashtra KCC, Limit ₹1,80,000, Outstanding ₹1,71,000 (95% utilization). Renewal due in 5 days!
   - **Scenario Purpose:** High financial stress; triggers `renewal_urgency: URGENT`, sets `human_review_required: True`, and elevates KCC renewal to Priority 1.

4. **Kailash Meena** (`44444444-4444-4444-4444-444444444444`):
   - **Location:** Bassi, Jaipur, Rajasthan (`26.91°N, 75.79°E`).
   - **Holding:** 1.2 hectares, Sandy Loam, Drip irrigation.
   - **Crops:** Primary Maize, Secondary Mustard.
   - **Credit:** BRKGB KCC, Limit ₹1,20,000, Outstanding ₹1,25,000 (over-limit). Overdue by 45 days, interest penalized to 11.5%.
   - **Scenario Purpose:** Default and penal interest recovery; demonstrates subvention forfeiture warnings.

5. **Bijoy Mahto** (`55555555-5555-5555-5555-555555555555`):
   - **Location:** Danapur, Patna, Bihar (`25.59°N, 85.14°E`).
   - **Holding:** 0.9 hectares (Marginal farmer), Alluvial Loamy.
   - **Crops:** Primary Wheat, Secondary Gram.
   - **Credit:** UBGB KCC, Limit ₹90,000, Outstanding ₹15,000 (16.7% utilization). Renewal in 180 days.

---

## 6. Pydantic Contracts & Shared Workflow State

Data exchange across agents, tools, and the API gateway is strictly governed by Pydantic v2 contracts in `schemas/workflow_state.py`.

### Schema Map & Data Progression

```mermaid
sequenceDiagram
    participant API as FastAPI Gateway
    participant State as WorkflowState
    participant S1 as ProfileAgent
    participant S2 as WeatherAgent
    participant S3 as MandiAgent
    participant S4 as CreditAgent
    participant S5 as SynthesisAgent

    API->>State: Initialize(farmer_id, run_id)
    State->>S1: Query Profile & KCC
    S1->>State: Store FarmerProfile & KCCDetails
    
    State->>S2: Pass Coordinates (lat, lon)
    S2->>State: Store WeatherResult (7-day rain, temps, flood/drought risk)
    
    State->>S3: Pass Commodity & Location
    S3->>State: Store MandiResult (modal prices, best market)
    
    State->>S4: Pass KCCDetails
    S4->>State: Store CreditResult (available credit, urgency, subvention note)
    
    State->>S5: Pass All Aggregated Results
    S5->>State: Store InsuranceResult (PMFBY via A2A)
    S5->>State: Store FinalRecommendation (Priority Actions, Summaries)
    State->>API: Return RecommendResponse
```

### Key Models & Automatic Calculations
1. **`KCCDetails`**: Uses a `@model_validator(mode="before")` to automatically compute `utilization_pct`:
   $$\text{utilization\_pct} = \frac{\text{outstanding}}{\text{sanctioned\_limit}} \times 100$$
2. **`CreditResult`**: Sets `renewal_urgency`:
   - `URGENT` if `overdue_days > 0` or `utilization_pct > 85%` or `renewal_due_date <= 30` days.
   - `UPCOMING` if `utilization_pct > 50%` or `renewal_due_date <= 60` days.
   - `OK` otherwise.
3. **`FinalRecommendation`**: Hardcodes safety attributes:
   - `advisory_only: bool = True` (cannot be overridden by prompt).
   - `human_review_required: bool` (set to `True` whenever severe weather or urgent loan renewals are present).

---

## 7. MCP (Model Context Protocol) Server & Tool Architecture

The system implements 3 standalone MCP servers conforming to the Model Context Protocol specifications:

### 1. `farmer_mcp_server.py`
- **Exposed Tools:**
  - `get_farmer_profile(farmer_id: str)`: Looks up verified demographic and agricultural profile.
  - `get_kcc_details(farmer_id: str)`: Looks up KCC account limits, outstanding balance, and repayment score.
- **Data Source:** PostgreSQL (`farmers`, `kcc_accounts`).
- **Guardrails:** UUID regex check (`is_valid_uuid`) blocks SQL injection and malformed requests before querying the database.

### 2. `weather_mcp_server.py`
- **Exposed Tools:**
  - `get_weather_forecast(lat: float, lon: float, location_name: str, days: int = 7)`
- **Data Source:** Live **Open-Meteo API** (free tier, no API key needed).
- **Caching:** Redis cache with 1-hour TTL (`weather:{lat}:{lon}:{days}`).
- **Agro-Meteorological Risk Heuristics:**
  - **Drought Risk HIGH:** Rain accumulation $< 5\text{ mm}$ AND peak temperature $\ge 38^\circ\text{C}$.
  - **Drought Risk MEDIUM:** Rain accumulation $< 10\text{ mm}$.
  - **Flood Risk HIGH:** Rain accumulation $> 120\text{ mm}$ (triggers field drainage clearing advisory).
  - **Flood Risk MEDIUM:** Rain accumulation $> 60\text{ mm}$ (warns against pesticide spraying).
- **Guardrail:** `validate_indian_coordinates(lat, lon)` restricts coordinates to the Indian subcontinent bounding box ($6.0^\circ\text{N} \le \text{lat} \le 38.0^\circ\text{N}$ and $68.0^\circ\text{E} \le \text{lon} \le 98.0^\circ\text{E}$).

### 3. `mandi_mcp_server.py`
- **Exposed Tools:**
  - `get_mandi_prices(commodity: str, state: str, district: str)`
- **Data Source Hierarchy:**
  1. **Redis Cache:** Checks key `mandi:{commodity}:{state}:{district}` (2-hour TTL).
  2. **Live Data.gov.in API:** Agmarknet API endpoint if `DATA_GOV_API_KEY` is provided.
  3. **Database Fallback:** Queries cached snapshot records from PostgreSQL `mandi_prices`.
- **Guardrail:** Commodity whitelist validation against `ALLOWED_CROPS`.

### CrewAI Tool Invocation Bridge (`tools/async_helper.py`)
CrewAI tools run synchronously (`_run()`), whereas MCP tool endpoints and database connections are asynchronous (`asyncio`). When invoked from an environment that is already running an event loop (such as FastAPI or pytest-asyncio), calling `asyncio.run()` causes `RuntimeError: Cannot run the event loop while another loop is running`.

`tools/async_helper.py` solves this cleanly:
```python
def run_coro_sync(coro: Coroutine) -> Any:
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(asyncio.run, coro)
            return future.result()
    else:
        return asyncio.run(coro)
```

---

## 8. CrewAI Agent Architecture & Sequential Orchestration

The project implements two operational pathways in `crews/kisan_crew.py`:

### Pathway 1: Live LLM Reasoning Crew (`build_crew()`)
Creates 5 CrewAI `Agent` instances powered by Groq `llama-3.1-8b-instant`:
1. **ProfileAgent** (`Agricultural Data & Farmer Identity Specialist`): Tools: `FarmerProfileTool`, `KCCLookupTool`.
2. **WeatherAgent** (`Agro-Meteorological Advisory Specialist`): Tools: `WeatherForecastTool`.
3. **MandiAgent** (`Agricultural Market & Commodity Price Analyst`): Tools: `MandiPricesTool`.
4. **CreditAgent** (`KCC Credit & Agricultural Finance Specialist`): Evaluates credit utilization and interest subvention.
5. **SynthesisAgent** (`Lead Agro-Financial Synthesis & Decision Orchestrator`): Tools: `InsuranceA2ATool`.

### Pathway 2: Deterministic Workflow Engine (`execute_workflow()`)
Used in production FastAPI requests and automated test suites:
- Executes the tool chain deterministically.
- Propagates state strictly through `WorkflowState`.
- Implements deterministic conflict resolution:
  - High flood/rainfall risk overrides routine pesticide spraying advice.
  - Urgent KCC renewal is automatically assigned **Priority 1**.
  - Confirmed PMFBY crop notifications calculate farm-specific premium liabilities.
- Enforces non-binding disclaimers and wraps results in `FinalRecommendation`.

---

## 9. Google ADK Insurance Specialist & A2A Communication Protocol

### The Architecture Problem
CrewAI and Google ADK are distinct agent frameworks. Rather than coupling them via direct Python imports or artificial function calls, Kisan Copilot implements real **Agent-to-Agent (A2A) protocol interoperability over HTTP**.

### The A2A Specification
The Google ADK Insurance microservice runs on port 8001 (`adk_agents/insurance_a2a_server.py`) and exposes:

1. **A2A Agent Card Discovery Endpoint:**
   `GET http://localhost:8001/.well-known/agent.json`
   Returns machine-readable capabilities:
   ```json
   {
     "name": "KisanInsuranceSpecialist",
     "description": "Autonomous ADK agent specializing in PMFBY agricultural insurance verification and premium estimation",
     "version": "1.0.0",
     "url": "http://localhost:8001",
     "skills": [
       {
         "id": "pmfby_lookup",
         "name": "PMFBY Scheme Benchmark Lookup",
         "tags": ["insurance", "pmfby", "agriculture", "financial_aid"]
       }
     ]
   }
   ```

2. **JSON-RPC 2.0 Message Endpoint:**
   `POST http://localhost:8001/`
   Accepts standard JSON-RPC requests:
   ```json
   {
     "jsonrpc": "2.0",
     "method": "message/send",
     "id": "req-101",
     "params": {
       "crop": "Wheat",
       "state": "Uttar Pradesh",
       "season": "Rabi",
       "land_area_ha": 1.5
     }
   }
   ```
   Returns:
   ```json
   {
     "jsonrpc": "2.0",
     "result": {
       "data_source": "PUBLIC_SCHEME_DATA",
       "crop": "Wheat",
       "state": "Uttar Pradesh",
       "season": "Rabi",
       "pmfby_eligible": true,
       "premium_pct": 1.5,
       "sum_insured_per_ha": 55000.0,
       "estimated_premium_for_farm": 1237.5,
       "enrollment_status": "NOT_CONFIRMED",
       "disclaimer": "Individual PMFBY policy enrollment NOT confirmed. Consult local bank branch, CSC, or Agriculture Department.",
       "error": null
     },
     "id": "req-101"
   }
   ```

### Client Execution & Resilient Fallback (`tools/insurance_a2a_tool.py`)
When `SynthesisAgent` executes `insurance_a2a_lookup`:
1. It sends an HTTP POST request to `http://localhost:8001/` with a 4.0-second timeout.
2. If the A2A server is running, the response is parsed from `data["result"]`.
3. If the A2A server is offline or fails, the tool **gracefully falls back** to invoking the internal `process_insurance_request()` function directly, logging that fallback was used so the workflow never crashes.

---

## 10. FastAPI Gateway & API Contract

The API gateway is implemented in `api/main.py` using FastAPI and uvicorn.

### Endpoints

#### 1. `GET /api/v1/health`
Returns the operational health of all supporting subsystems:
```json
{
  "status": "HEALTHY",
  "version": "1.0.0",
  "database": "CONNECTED",
  "redis": "CONNECTED",
  "adk_a2a_service": "ONLINE"
}
```
*(If the A2A daemon is stopped, `adk_a2a_service` reports `"OFFLINE (In-process fallback active)"` and overall status remains functional).*

#### 2. `POST /api/v1/recommend`
Executes the multi-agent pipeline for a farmer UUID.

- **Request Body (`RecommendRequest`):**
  ```json
  {
    "farmer_id": "11111111-1111-1111-1111-111111111111",
    "note": "Optional farmer inquiry note"
  }
  ```

- **HTTP Status Codes:**
  - `200 OK`: Successful multi-agent evaluation.
  - `400 Bad Request`: Invalid UUID format or prompt-injection attempt detected.
  - `404 Not Found`: Farmer UUID does not exist in database.
  - `500 Internal Server Error`: Unhandled system failure.

- **Real Response Example (`RecommendResponse`):**
  ```json
  {
    "run_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
    "status": "COMPLETED",
    "farmer_id": "11111111-1111-1111-1111-111111111111",
    "recommendation": {
      "run_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
      "generated_at": "2026-10-24T12:00:00.000000",
      "farmer_id": "11111111-1111-1111-1111-111111111111",
      "farmer_name": "Ramesh Kumar (Synthetic)",
      "crop": "Wheat",
      "location": "Meerut, Uttar Pradesh",
      "advisory_only": true,
      "human_review_required": false,
      "human_review_reason": null,
      "recommended_actions": [
        {
          "priority": 2,
          "category": "MARKET",
          "action": "Plan produce transport to Hapur (₹2,360/Qtl)",
          "rationale": "Highest modal price observed at ₹2,360/Qtl across surveyed mandis.",
          "evidence_sources": ["APMC Mandi records (CACHED)"],
          "confidence": "MEDIUM",
          "requires_human_confirmation": false,
          "human_confirmation_reason": null
        },
        {
          "priority": 3,
          "category": "WEATHER",
          "action": "Proceed with scheduled weeding and fertilizer application",
          "rationale": "Favorable weather window with moderate temperatures and no severe weather events.",
          "evidence_sources": ["Open-Meteo (CACHED)"],
          "confidence": "MEDIUM",
          "requires_human_confirmation": false,
          "human_confirmation_reason": null
        },
        {
          "priority": 3,
          "category": "INSURANCE",
          "action": "Verify PMFBY crop insurance enrolment for Wheat",
          "rationale": "Eligible crop under state notification. Estimated farm premium: ₹1,238 (Sum insured: ₹55,000/ha).",
          "evidence_sources": ["PMFBY Public Scheme Notifications 2024-25 via ADK A2A"],
          "confidence": "HIGH",
          "requires_human_confirmation": true,
          "human_confirmation_reason": "Insurance policy issuance requires CSC or bank application before notification cut-off date."
        }
      ],
      "weather_summary": "Favorable conditions with 0.0 mm rain and peak temp 32.0°C. Proceed with routine field operations.",
      "market_summary": "Surveyed 3 mandis for Wheat. Best rate: Hapur (₹2,360/Qtl).",
      "credit_summary": "KCC account in good standing. Eligible for interest subvention on timely renewal.",
      "insurance_summary": "Individual PMFBY policy enrollment NOT confirmed. Consult local bank branch, CSC, or Agriculture Department.",
      "missing_or_stale_data": [],
      "safety_warnings": [
        "Advisory non-binding: Farmer must verify market transport logistics and bank terms independently."
      ],
      "model_used": "llama-3.1-8b-instant",
      "execution_time_sec": 0.38
    },
    "errors": [],
    "execution_time_sec": 0.38
  }
  ```

---

## 11. Security Guardrails, Telemetry, and Observability

### Input Sanitization & Guardrails (`security/guardrails.py`)
1. **UUID Format Enforcement:** Rejects any input that does not match standard 36-character hexadecimal UUID regex before it touches database or agent logic.
2. **Geographical Territory Bounding Box:** Rejects latitude/longitude coordinates outside India ($6.0^\circ\text{N} \le \text{lat} \le 38.0^\circ\text{N}$, $68.0^\circ\text{E} \le \text{lon} \le 98.0^\circ\text{E}$).
3. **Prompt Injection Defense:** Regex pattern matching detects and rejects adversarial instructions:
   - `ignore previous instructions`
   - `system prompt`
   - `you are now in developer mode`
   - `disregard all rules`
   - `<script>`, `exec(`, `eval(`
4. **Catalog Whitelisting:** Agricultural commodities and states are validated against known vetted sets (`ALLOWED_CROPS`, `ALLOWED_STATES`).

### Observability & Spans (`observability/callbacks.py`)
The `WorkflowTelemetry` class tracks every run:
- Generates a unique `run_id`.
- Records individual timing spans for each agent/tool step:
  - `ProfileAgent_MCP_Lookup`
  - `WeatherAgent_MCP_Lookup`
  - `MandiAgent_MCP_Lookup`
  - `CreditAgent_Analysis`
  - `SynthesisAgent_A2A_Insurance`
  - `SynthesisAgent_FinalCompilation`
- Captures input payloads, output snippets, execution durations, and error traces.
- Connects to **Langfuse Cloud** if credentials exist; otherwise defaults seamlessly to structured Python logger without crashing.

---

## 12. Dependency & Environment Configuration

### Python Environment
- **WSL Distribution:** `Ubuntu-22.04-D`
- **Virtual Environment Location:** `~/.venvs/kisan`
- **Python Version:** 3.11.15 (managed via pyenv in `/home/prakhar/.pyenv`)

### Installed Packages Verification
- `crewai`: 1.15.30
- `litellm`: 1.106.2
- `mcp`: 1.30.0
- `fastapi`: 0.162.0
- `uvicorn`: 0.54.0
- `pydantic`: 2.12.5
- `sqlalchemy`: 2.1.6
- `psycopg2-binary`: 2.9.13
- `asyncpg`: 0.32.0
- `redis`: 8.1.0
- `httpx`: 0.28.1
- `groq`: 1.7.0
- `langfuse`: 5.0.4
- `pytest`: 9.1.1
- `pytest-asyncio`: 1.4.0

### Environment Variables Template (`.env.example`)
```bash
# LLM Provider (Groq Cloud)
GROQ_API_KEY=gsk_your_groq_api_key_here
GROQ_MODEL=llama-3.1-8b-instant

# Relational Database (PostgreSQL)
DATABASE_URL=postgresql://kisan:kisan_pass@localhost:5432/kisan_db

# Cache / In-Memory Store (Redis)
REDIS_URL=redis://localhost:6379/0

# Government Agricultural APIs (Optional)
DATA_GOV_API_KEY=your_data_gov_in_api_key_here

# Open-Meteo Weather API
OPEN_METEO_BASE_URL=https://api.open-meteo.com/v1/forecast

# Google ADK A2A Insurance Agent Service
ADK_INSURANCE_AGENT_URL=http://localhost:8001

# Observability (Langfuse — Optional)
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_HOST=https://cloud.langfuse.com

# Application Settings
ENVIRONMENT=development
LOG_LEVEL=INFO
API_HOST=0.0.0.0
API_PORT=8000
```

---

## 13. Testing Strategy, Verified Test Results & Limitations

### Verified Test Run
All 20 tests were executed in the project virtual environment via:
```bash
wsl -d Ubuntu-22.04-D -u prakhar -- bash -c "cd /mnt/c/Users/praba/OneDrive/Desktop/KisanCopilot && source ~/.venvs/kisan/bin/activate && export PYTHONPATH=. && pytest -v"
```

**Outcome:** `20 passed, 15 warnings in 51.34s` (100% pass rate).

### Test Suite Breakdown

| Test File | Test Case | Technique Used | Real vs Mocked |
|:---|:---|:---|:---|
| `test_mcp_servers.py` | `test_farmer_mcp_profile_lookup` | Real DB query | **Real DB** |
| `test_mcp_servers.py` | `test_farmer_mcp_kcc_lookup` | Real DB query | **Real DB** |
| `test_mcp_servers.py` | `test_farmer_mcp_invalid_uuid_guardrail` | Input check | **Real Logic** |
| `test_mcp_servers.py` | `test_weather_mcp_forecast` | Open-Meteo / Redis | **Real API + Redis** |
| `test_mcp_servers.py` | `test_weather_mcp_boundary_guardrail` | Lat/Lon check | **Real Logic** |
| `test_mcp_servers.py` | `test_mandi_mcp_cached_lookup` | PostgreSQL query | **Real DB** |
| `test_a2a_communication.py`| `test_a2a_agent_card_discovery` | TestClient HTTP GET | **In-process TestClient** |
| `test_a2a_communication.py`| `test_a2a_json_rpc_pmfby_eligible` | TestClient JSON-RPC | **In-process TestClient** |
| `test_a2a_communication.py`| `test_a2a_json_rpc_invalid_crop_guardrail`| TestClient Guardrail| **In-process TestClient** |
| `test_a2a_communication.py`| `test_insurance_tool_execution` | Tool wrapper | **Real Tool + Fallback** |
| `test_agents.py` | `test_agent_initialization` | CrewAI creation | **Real CrewAI Object** |
| `test_orchestration.py` | `test_kisan_crew_end_to_end` | Pipeline execution | **Real Workflow** |
| `test_orchestration.py` | `test_urgent_kcc_renewal_flag` | Pipeline execution | **Real Workflow** |
| `test_orchestration.py` | `test_orchestration_error_fallback` | Invalid UUID query | **Real Workflow** |
| `test_orchestration.py` | `test_telemetry_span_recording` | Span recording | **Real Telemetry** |
| `test_api_gateway.py` | `test_health_endpoint` | Starlette TestClient | **Real DB & Redis** |
| `test_api_gateway.py` | `test_recommend_endpoint_success` | Starlette TestClient | **Real Workflow** |
| `test_api_gateway.py` | `test_recommend_invalid_uuid` | Starlette TestClient | **Real Guardrail** |
| `test_api_gateway.py` | `test_recommend_prompt_injection` | Starlette TestClient | **Real Guardrail** |
| `test_api_gateway.py` | `test_recommend_farmer_not_found` | Starlette TestClient | **Real DB (404)** |

---

## 14. External Integrations, Credential Requirements & Data Provenance

| Service | Protocol | Key Required? | Fallback if Key Absent |
|:---|:---|:---|:---|
| **PostgreSQL 14** | `postgresql+psycopg2://` | Local credentials | None (mandatory service) |
| **Redis 6.0** | `redis://localhost:6379/0` | No credentials | Bypasses cache, calls API/DB directly |
| **Open-Meteo Weather** | HTTP REST | **None** (Open Tier) | Returns error JSON if internet down |
| **Data.gov.in Agmarknet**| HTTP REST | Optional (`DATA_GOV_API_KEY`) | Falls back to cached DB `mandi_prices` |
| **Groq Cloud** | HTTP REST (CrewAI LLM) | Yes (`GROQ_API_KEY`) | `execute_workflow` runs deterministically without key |
| **Google ADK A2A** | HTTP JSON-RPC 2.0 | **None** (Internal Port 8001) | Falls back to direct in-process module call |
| **Langfuse Observability**| HTTP REST | Optional | Defaults to local Python logging |

---

## 15. Current Implementation Gaps & Technical Risks

1. **Git Repository Initialization**: The project directory has a `.gitignore` file, but `git init` has not yet been executed.
2. **PostgreSQL Persistence in WSL**: WSL 2 does not keep background systemd services active across complete Windows restarts or host sleep states unless started.
3. **Live Groq LLM Kickoff**: While `execute_workflow()` is verified and operational, running `KisanCrew.build_crew().kickoff()` requires a valid Groq API key in `.env`.
4. **Agmarknet Live API Rate Limits**: Data.gov.in API keys occasionally experience rate limits or downtime. The PostgreSQL snapshot table provides reliable continuity.

---

## 16. Remaining Project Roadmap (Prioritized)

```mermaid
gantt
    title Kisan Copilot Remaining Implementation Roadmap
    dateFormat  YYYY-MM-DD
    section Phase 5 (Frontend)
    React + Vite Setup & Tailwind / CSS Tokens :2026-10-25, 2d
    Farmer Profile Selector & Weather Card     :2026-10-27, 2d
    Mandi Price Table & KCC Credit Meter       :2026-10-29, 2d
    Advisory Disclaimer & Review Banner        :2026-10-31, 1d
    section Phase 7 (Evaluation)
    12-Scenario Automated Benchmark Suite      :2026-11-01, 3d
    CSV Generation (Latency, Tokens, Precision):2026-11-04, 2d
    section Phase 8 (Deployment)
    Dockerfiles (API, ADK) & Render.yaml       :2026-11-06, 2d
    Vercel Frontend Deployment                 :2026-11-08, 1d
    section Phase 9 (Viva Defense)
    Slide Deck & Architecture Walkthrough      :2026-11-09, 2d
```

---

## 17. Troubleshooting Reference

### Issue: `psycopg2.OperationalError: could not connect to server: Connection refused`
- **Cause:** PostgreSQL is not running in WSL.
- **Fix:** In WSL terminal: `sudo service postgresql start`.

### Issue: `redis.exceptions.ConnectionError: Error 111 connecting to localhost:6379`
- **Cause:** Redis server is stopped.
- **Fix:** In WSL terminal: `sudo service redis-server start`.

### Issue: `RuntimeError: Cannot run the event loop while another loop is running`
- **Cause:** Invoking `asyncio.run()` from an active async event loop in FastAPI or pytest.
- **Fix:** Use `tools/async_helper.py:run_coro_sync()`.

### Issue: `AttributeError: 'FarmerProfile' object has no attribute 'village'`
- **Cause:** Pydantic schema mismatch with database columns.
- **Fix:** Already resolved in `schemas/workflow_state.py` line 13.

---

## 18. Viva Defense Guide: Architectural Decisions & FAQ

### Q1: Why use a multi-agent system rather than a single LLM prompt with all data?
**Answer:** Monolithic prompts suffer from:
1. **Context Window Contamination:** Weather data, wholesale price tickers, and loan ledger terms compete for attention, increasing hallucination rates.
2. **Framework Isolation:** Crop insurance rules require specialized logic (Google ADK) that cannot run inside a CrewAI agent definition.
3. **Auditability:** Independent specialist spans allow us to measure the exact latency and output of each domain step.

### Q2: Why use MCP (Model Context Protocol)?
**Answer:** MCP standardizes tool definitions and separates data ingestion from agent business logic. MCP servers isolate database credentials and API requests, preventing agents from issuing arbitrary SQL commands.

### Q3: How is Agent-to-Agent (A2A) communication implemented?
**Answer:** The Google ADK Insurance Agent runs as an autonomous HTTP microservice on port 8001. It exposes its capabilities via an **Agent Card** at `/.well-known/agent.json` and accepts requests formatted as **JSON-RPC 2.0** messages (`method: "message/send"`). The CrewAI `InsuranceA2ATool` acts as an HTTP client communicating across network boundaries.

### Q4: How does Kisan Copilot protect farmers from AI hallucinations?
**Answer:** 
1. **Deterministic Guardrails:** Hardcoded safety tags (`advisory_only: True`).
2. **Human-in-the-Loop Flags:** `human_review_required: True` is enforced whenever heavy rainfall warnings or urgent loan renewal deadlines appear.
3. **Ground-Truth Data:** Mandi prices and weather data are grounded in real public APIs and cached database records.
