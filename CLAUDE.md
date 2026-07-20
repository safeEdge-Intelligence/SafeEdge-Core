# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

SafeEdge Intelligence: an industrial safety platform that fuses IoT/SCADA telemetry, digital work permits, and maintenance records into a single compound risk score per plant zone, to catch dangerous combinations (e.g. a sub-threshold gas reading co-occurring with an active hot-work permit) that a single-sensor threshold alarm would miss.

Three-tier design (see `architecture_diagram (1).png` / `er_diagram.png`):

- **Edge Gateway** — `data_simulation/`: generates the mock plant dataset (no real SCADA/IoT hardware in this repo).
- **Unified AI Backend** — `backend_fastapi/`: FastAPI read API + risk-scoring logic, backed by Postgres/TimescaleDB.
- **Visualization** — `frontend_dashboard/`: React data explorer consuming the backend API.

Current branch `feature/ml_model` is a multi-contributor branch — check `git log` before assuming a file's owner or intent; other people are actively pushing here.

## Commands

### Backend (`backend_fastapi/`)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # edit DATABASE_URL if your Postgres user/password differ
uvicorn app.main:app --reload --port 8000
```

- Docs: `http://localhost:8000/docs` (Swagger) · `http://localhost:8000/openapi.json`
- No pytest suite exists. `app/ai_engine/test_ai.py` is a manual smoke script (builds a sample `AIInput`, prints the result) — run with `python -m app.ai_engine.test_ai` from `backend_fastapi/` (venv active).
- No backend linter/formatter is configured.

### Frontend (`frontend_dashboard/`)

```bash
npm install
cp .env.example .env           # VITE_API_BASE_URL, defaults to http://localhost:8000/api/v1
npm run dev                    # http://localhost:5173
npm run build
npm run lint                   # oxlint — react/rules-of-hooks is an error, not just a warning
```

### Database — schema + seed, in this exact order

```bash
createdb safeedge
psql -d safeedge -f data_simulation/db/schema.sql            # zone, work_permit, sensor_reading, maintenance_record, compound_risk_event, rag_match
psql -d safeedge -f data_simulation/db/schema_extended.sql   # worker, worker_location, cctv_event, shift_log, near_miss_report, incident_report
psql -d safeedge -f data_simulation/db/schema_scada.sql      # iot_sensor, scada_tag_reading, actuator_state, plc_alarm_event, ot_network_log
psql -d safeedge -f data_simulation/db/seed/load_seed.sql        # run from repo root — zone rows + worker/cctv/shift_log/near_miss_report
psql -d safeedge -f data_simulation/db/seed/load_seed_scada.sql  # run from repo root — iot_sensor/scada_tag_reading/actuator_state/plc_alarm_event/ot_network_log
```

If `timescaledb` isn't installed, comment out `CREATE EXTENSION IF NOT EXISTS timescaledb;` and the `SELECT create_hypertable(...)` calls in the schema files — tables still work as plain Postgres tables.

`data_simulation/db/seed/{work_permit,sensor_reading,maintenance_record,compound_risk_event,rag_match,incident_report}.csv` (the core Agent A/B/C dataset) already exist and are populated, but **there is currently no committed loader script for them** (unlike `load_seed.sql`/`load_seed_scada.sql` for the other two layers) — write one following the same `\copy` pattern if seeding a fresh database.

`data_simulation/generate_scada_data.py` regenerates the SCADA/IoT seed CSVs deterministically (`random.seed(21)`, `NOW` pinned to `2026-07-04T06:54:15+00:00` rather than `datetime.now()`, so reruns are byte-for-byte identical). There is no equivalent generator script currently in the repo for the core dataset CSVs.

`data_simulation/init_schema.sql` is a separate, unused draft schema (different table names: `plant_zones`, `work_permits`, `shift_handovers`) from early task-division notes between contributors — it is not applied anywhere and does not describe the live schema.

### ML pipeline

```bash
cd backend_fastapi
python app/scripts/build_training_dataset.py   # data_simulation/db/seed/*.csv -> training_dataset.csv (repo root), aggregated per zone_id
python app/scripts/train_model.py              # training_dataset.csv -> saved_models/{risk_model.pkl,label_encoder.pkl} (repo root)
```

`train_model.py` trains a `RandomForestClassifier` to predict `compound_risk_event.decision` from the other per-zone aggregated features, explicitly dropping `a_score`/`b_multiplier`/`c_floor`/`risk_score` as leakage columns (since those are the formula's own inputs/output for the label it's predicting).

## Backend architecture

Layered, one job per layer, higher layers depend on abstractions not concrete classes:

```
app/
  models/        SQLAlchemy ORM models — one file per schema file (core.py / extended.py / scada.py)
  schemas/       Pydantic response schemas (from_attributes=True), same core/extended/scada split
  repositories/  base.py: AbstractRepository (ABC) + generic SQLAlchemyRepository[Model] — the
                 Dependency Inversion seam. Routes/services never import SQLAlchemy directly.
  services/      base.py: ResourceService wraps a repository; owns pagination-cap enforcement
                 and get-by-id lookup.
  api/
    wiring.py    Composition root — the one place a repository is built and handed to a service.
    deps.py      Shared FastAPI dependencies (DB session, pagination params)
    routes/      Thin controllers (HTTP <-> service only): core.py / extended.py / scada.py
                 (one per schema file) + health.py + dataset.py + ai.py
  core/
    config.py    pydantic-settings (DATABASE_URL, CORS_ORIGINS, page sizes) from .env
    database.py  Async engine, session factory, declarative Base
  ai_engine/     Independent rule-based risk-scoring pipeline (see below) — not a repository/
                 service/route layer, self-contained.
  scripts/       One-off data/ML scripts (not part of the running app): build_training_dataset.py, train_model.py
  main.py        App factory, CORS, router mounting
```

Adding a resource: add the ORM model, add the schema, add one `make_service(...)` call in a route file, add route functions. The repository/service layers don't change (Open/Closed).

Every list endpoint takes `?skip=&limit=` and returns `{ items, total, skip, limit }`. `GET /api/v1/dataset/all` (optionally `?zone_id=`) returns every table in one payload for LLM/agent consumption instead of one call per table — rows per table capped at 50,000 as a safety ceiling.

### Two independent risk-scoring systems — do not conflate them

1. **The Weighted Contextual Scoring Model** (the platform's core pitch): `combined_score = min(1.0, a_score * b_multiplier + c_floor)`, `a_score = min(1.0, lel_pct/25 + rate_of_change*0.3)`, decision thresholds ≥0.80 CRITICAL / ≥0.50 WARNING / else MONITOR. This isn't code — it's the formula baked into the `compound_risk_event` table's data (and mirrored in `rag_match`, `work_permit.hazard_multiplier`, `maintenance_record`), served read-only through `/api/v1/risk-events` etc. There is no live orchestrator computing this on new data yet; the table is a static, formula-generated snapshot.
2. **`app/ai_engine/`** — a completely separate, independently-authored (by another contributor) 0–100 point-weighted rule engine plus a trained `RandomForestClassifier`:

   - `models.py` → `AIInput`/`FeatureVector`/`RiskResult`/`AIResponse` Pydantic types
   - `data_mapper.py` → maps raw DB rows into `AIInput`
   - `feature_builder.py` → `AIInput` into a flat `FeatureVector` (temperature, gas_level, pressure, worker_count, helmet_violations, fire/smoke flags, alarm_count, maintenance_active)
   - `risk_engine.py` → additive point scoring against `config.py` thresholds/weights (e.g. gas ≥80 = +40, fire = +50), capped at 100, bucketed CRITICAL/HIGH/MEDIUM/LOW
   - `recommendation.py` → canned remediation strings keyed off risk level + reason keywords
   - `service.py` (`AIService.predict`) → chains the four steps above
   - `app/services/ai_service.py` (`AIInferenceService`, a *different* class, easy to confuse with the one above) wraps `AIService` for async use in a route

   **`app/api/routes/ai.py`'s `POST /api/v1/ai/predict/{zone_id}` is currently a stub** — it does not call `AIInferenceService`/`AIService`/`DataMapper` at all, just returns a "under development" message. The full engine is built and there's a trained model in `saved_models/`, but nothing in the route layer wires them together yet.

   This engine's thresholds (gas ≥80/60, temperature ≥60/45 °C) are on a completely different scale than the Weighted Contextual Scoring Model's `lel_pct` (0–25+ range, LEL %) — they are not interchangeable and don't share config.

### Known cross-cutting gotcha

`CORSMiddleware` in `main.py` sets `allow_methods=["GET"]` — if `/api/v1/ai/predict/{zone_id}` (POST) is ever wired up and called from the frontend, it will fail CORS preflight until that's widened.

## Frontend architecture (MVC)

```
src/
  models/         apiClient.js (fetch wrapper) · resources.js (registry: one entry per backend
                   resource — path, table columns, filter fields — drives nav/table/filters from
                   a single source of truth) · healthModel.js
  controllers/    useResourceList / useHealth / useResourceCounts hooks — all fetch orchestration
                   and state; no JSX, no fetch() in views
  views/
    layout/        AppLayout (shell), Sidebar (nav grouped Core/Extended/SCADA)
    components/    DataTable, FilterBar, Pagination, StatusPill, HealthBadge
    pages/         HomePage (per-resource row counts), ResourcePage (generic filterable/paginated
                   table driven entirely by a `resources.js` entry)
```

Adding a resource to the UI = one new entry in `models/resources.js`; nav link, table, and filters follow automatically.

## Data model reference

| Table                                                                                              | Layer    | Notes                                                                                                                          |
| -------------------------------------------------------------------------------------------------- | -------- | ------------------------------------------------------------------------------------------------------------------------------ |
| `zone`                                                                                           | core     | 6 fixed zones (Coke Oven Battery, Storage Yard, Gas Recovery Unit, Blast Furnace Complex, Rolling Mill, Electrical Substation) |
| `work_permit`                                                                                    | core     | `hazard_multiplier`: 1.0 none / 1.8 electrical / 2.5 hot work — Agent B input                                               |
| `sensor_reading`                                                                                 | core     | LEL gas hypertable,`metric='LEL_PCT'` — Agent A input                                                                       |
| `maintenance_record`                                                                             | core     | Agent C floor-risk input                                                                                                       |
| `compound_risk_event`                                                                            | core     | orchestrator/formula output;`decision` is what `train_model.py` predicts                                                   |
| `rag_match`                                                                                      | core     | OISD/Factory Act citations, FK'd to`compound_risk_event`                                                                     |
| `worker`, `worker_location`                                                                    | extended | geospatial heatmap feed                                                                                                        |
| `cctv_event`, `shift_log`, `near_miss_report`, `incident_report`                           | extended | RAG grounding / human-factor data                                                                                              |
| `iot_sensor`, `scada_tag_reading`, `actuator_state`, `plc_alarm_event`, `ot_network_log` | scada    | process/control/alarm/network telemetry beyond LEL gas                                                                         |

`sensor_reading`, `worker_location`, `scada_tag_reading` are TimescaleDB hypertables with no single-row primary key (composite `(id, recorded_at)`); `actuator_state` has a real composite PK. These have no `GET .../{id}` detail route in the backend — list-only.
