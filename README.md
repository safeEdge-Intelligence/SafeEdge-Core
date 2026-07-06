# SafeEdge Intelligence — Backend API

Read-only FastAPI service over the SafeEdge plant safety dataset: zones,
telemetry, work permits, maintenance records, compound risk events, RAG
citations, workers, CCTV, and the SCADA/IoT layer — 17 tables in total.

## Architecture

Layered, SOLID-oriented design — each layer has one job, and higher layers
depend on abstractions, not concrete implementations:

```
app/
  models/        SQLAlchemy ORM models, one file per source schema
                 (core.py / extended.py / scada.py — mirrors
                 data_simulation/db/schema*.sql exactly)
  schemas/       Pydantic response schemas (from_attributes=True)
  repositories/  AbstractRepository (ABC) + generic SQLAlchemyRepository[Model]
                 — the Dependency Inversion seam. Routes/services never
                 import SQLAlchemy directly.
  services/      ResourceService wraps a repository; owns pagination-cap
                 enforcement and get-by-id lookup.
  api/
    wiring.py    Composition root — the one place a repository is built
                 and handed to a service. Swapping storage later touches
                 only this file.
    deps.py      Shared FastAPI dependencies (DB session, pagination params)
    routes/      Thin controllers: HTTP <-> service translation only.
                 core.py / extended.py / scada.py (one file per source
                 schema) + health.py + dataset.py
  core/
    config.py    Settings via pydantic-settings (DATABASE_URL, CORS, page sizes)
    database.py  Async engine, session factory, declarative Base
  main.py        App factory, CORS, router mounting
```

Adding a resource means: add the ORM model, add the schema, add one
`make_service(...)` call and a couple of route functions. The repository and
service layers never change (Open/Closed Principle).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # edit DATABASE_URL if your Postgres user/password differ
```

Requires the `safeedge` Postgres database already created and migrated —
see `../data_simulation/db/README.md` for schema + seed loading.

## Run

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

- Interactive docs (Swagger UI): http://localhost:8000/docs
- OpenAPI spec: http://localhost:8000/openapi.json
- Postman: import the OpenAPI spec directly (Import → Link →
  `http://localhost:8000/openapi.json`) for an always-in-sync collection, or
  just paste any URL below into a GET request.

## Health checks

| Endpoint | Checks |
|---|---|
| `GET /health` | Process is up (liveness) |
| `GET /api/v1/health/db` | Process is up **and** can reach Postgres (readiness — runs `SELECT 1`) |

## Endpoints

Base URL: `http://localhost:8000/api/v1`. Every list endpoint supports
`?skip=&limit=` (default 100, max 1000) and returns
`{ items, total, skip, limit }`.

### Core (Agent A/B/C dataset)

| Table | Endpoint | Filters |
|---|---|---|
| zone | `GET /zones`, `GET /zones/{zone_id}` | — |
| work_permit | `GET /permits`, `GET /permits/{permit_id}` | `zone_id`, `status`, `permit_type` |
| sensor_reading | `GET /sensor-readings` | `zone_id`, `sensor_id`, `metric`, `since`, `until` |
| maintenance_record | `GET /maintenance-records`, `.../{maintenance_id}` | `zone_id`, `sensor_id`, `since`, `until` |
| compound_risk_event | `GET /risk-events`, `.../{event_id}` | `zone_id`, `decision`, `since`, `until` |
| rag_match | `GET /rag-matches`, `.../{match_id}` | `risk_event_id` |

### Extended

| Table | Endpoint | Filters |
|---|---|---|
| worker | `GET /workers`, `.../{worker_id}` | `zone_id` (assigned_zone_id), `role` |
| worker_location | `GET /worker-locations` | `zone_id`, `worker_id`, `since`, `until` |
| cctv_event | `GET /cctv-events`, `.../{event_id}` | `zone_id`, `event_type`, `camera_id`, `since`, `until` |
| shift_log | `GET /shift-logs`, `.../{shift_log_id}` | `zone_id` |
| near_miss_report | `GET /near-miss-reports`, `.../{report_id}` | `zone_id`, `category`, `severity`, `since`, `until` |
| incident_report | `GET /incident-reports`, `.../{incident_id}` | `zone_id`, `severity`, `since`, `until` |

### SCADA / IoT

| Table | Endpoint | Filters |
|---|---|---|
| iot_sensor | `GET /iot-sensors`, `.../{sensor_id}` | `zone_id`, `sensor_type` |
| scada_tag_reading | `GET /scada-readings` | `zone_id`, `sensor_id`, `since`, `until` |
| actuator_state | `GET /actuator-states` | `zone_id`, `actuator_id`, `since`, `until` |
| plc_alarm_event | `GET /plc-alarms`, `.../{alarm_id}` | `zone_id`, `severity`, `acknowledged`, `since`, `until` |
| ot_network_log | `GET /network-logs`, `.../{packet_id}` | `zone_id`, `protocol`, `flagged_anomalous`, `since`, `until` |

### Aggregate

| Endpoint | Purpose |
|---|---|
| `GET /dataset/all` | Every table in one JSON payload, for an LLM/agent orchestrator to ingest in one call instead of 17. Optional `?zone_id=` scopes every zone-linked table to one zone (e.g. `?zone_id=ZONE_C`). Rows per table are capped at 50,000 as a safety ceiling, not a real-world limit today. |

## Known data gap

`work_permit`, `sensor_reading`, `maintenance_record`, `compound_risk_event`,
`rag_match`, and `incident_report` currently return `0` rows — that core
Agent A/B/C demo dataset exists as schema only; see
`../data_simulation/db/README.md` for the full picture.

## Tech

FastAPI · SQLAlchemy 2.0 (async) · asyncpg · Pydantic v2 · pydantic-settings · Postgres/TimescaleDB
