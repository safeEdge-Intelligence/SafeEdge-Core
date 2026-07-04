# SafeEdge Postgres seed

Postgres schema + mock-data seed for the extended dataset (geospatial heatmap,
CCTV analytics, shift handover, incident/near-miss RAG grounding).

## Layout

- `schema.sql` — core tables (`zone`, `work_permit`, `sensor_reading`,
  `maintenance_record`, `compound_risk_event`, `rag_match`). These didn't
  exist anywhere in the repo, so this file was authored from the RAD solution
  doc's Data Architecture section rather than copied from an existing source.
- `schema_extended.sql` — `worker`, `worker_location`, `cctv_event`,
  `shift_log`, `near_miss_report`, `incident_report` (as provided, mojibake
  em-dashes cleaned up).
- `schema_scada.sql` — `iot_sensor`, `scada_tag_reading`, `actuator_state`,
  `plc_alarm_event`, `ot_network_log` (process/control/alarm/network data
  layers beyond the core LEL gas `sensor_reading`).
- `seed/*.csv` — the mock data, cleaned.
- `seed/load_seed.sql` — `\copy`-based loader for the extended dataset.
- `seed/load_seed_scada.sql` — `\copy`-based loader for the SCADA/IoT dataset.
- `summary_extended.json` / `summary_scada.json` — dataset summaries as
  provided, kept for reference.
- `../generate_scada_data.py` — the seeded generator that produces the
  `seed/{iot_sensor,scada_tag_reading,actuator_state,plc_alarm_event,ot_network_log}.csv`
  files. `NOW` is pinned to `2026-07-04T06:54:15+00:00` (matching the rest of
  the dataset's timeline) instead of `datetime.now()`, so re-running it
  reproduces the exact same files byte-for-byte.

## Usage

```bash
createdb safeedge
psql -d safeedge -f data_simulation/db/schema.sql
psql -d safeedge -f data_simulation/db/schema_extended.sql
psql -d safeedge -f data_simulation/db/schema_scada.sql
psql -d safeedge -f data_simulation/db/seed/load_seed.sql        # run from repo root
psql -d safeedge -f data_simulation/db/seed/load_seed_scada.sql  # run from repo root
```

If the `timescaledb` extension isn't installed, comment out the
`CREATE EXTENSION IF NOT EXISTS timescaledb;` line and the two
`SELECT create_hypertable(...)` calls — the tables still work as plain
Postgres tables, just without hypertable partitioning.

## Known data gaps (see validation notes)

- `incident_report` ships with no rows: `summary_extended.json` claims
  `"historical_incident_reports": 3`, but no incident_report CSV was provided.
- `worker_location.csv` was regenerated programmatically (same 15 workers,
  same 6 zones, same real starting positions, same 04:29:05–06:29:05 / 30s
  cadence, seeded RNG) rather than hand-transcribed, since it's unstructured
  filler telemetry with no narrative significance elsewhere in the docs. Swap
  in the original file if exact point-for-point values matter downstream.
