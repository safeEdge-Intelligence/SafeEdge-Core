-- =============================================================
-- SafeEdge Intelligence -- Core Schema
-- Target database: safeedge
-- Covers the "core dataset" that schema_extended.sql builds on:
--   zone, work_permit, sensor_reading, maintenance_record,
--   compound_risk_event, rag_match
-- Values for B_multiplier / C_floor follow the Weighted Contextual
-- Scoring Model in the SafeEdge solution doc (Appendix B).
-- =============================================================

-- TimescaleDB is optional: skip it silently if the extension isn't
-- available (e.g. plain Postgres.app), tables just stay regular tables.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_available_extensions WHERE name = 'timescaledb') THEN
        EXECUTE 'CREATE EXTENSION IF NOT EXISTS timescaledb';
    END IF;
END $$;

-- ---------------------------------------------------------------
-- zone: plant zone reference table
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS zone (
    zone_id     TEXT PRIMARY KEY,     -- e.g. 'ZONE_A'
    zone_name   TEXT NOT NULL,
    description TEXT
);

-- ---------------------------------------------------------------
-- work_permit: digital permit-to-work register (Agent B input)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS work_permit (
    permit_id         SERIAL PRIMARY KEY,
    zone_id           TEXT NOT NULL REFERENCES zone(zone_id),
    permit_type       TEXT NOT NULL,   -- HOT_WORK | ELECTRICAL | CONFINED_SPACE | STANDARD
    status            TEXT NOT NULL DEFAULT 'ACTIVE',  -- ACTIVE | SUSPENDED | CLOSED
    issued_to         TEXT,
    valid_from        TIMESTAMPTZ NOT NULL,
    valid_until       TIMESTAMPTZ NOT NULL,
    hazard_multiplier DOUBLE PRECISION NOT NULL DEFAULT 1.0,  -- 1.0 none | 1.8 electrical | 2.5 hot work
    baseline_risk     DOUBLE PRECISION NOT NULL DEFAULT 0.05  -- 0.05-0.15 per Agent C floor rules
);

-- ---------------------------------------------------------------
-- sensor_reading: TimescaleDB hypertable -- high-frequency IoT/SCADA telemetry
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sensor_reading (
    sensor_id     TEXT NOT NULL,
    zone_id       TEXT NOT NULL REFERENCES zone(zone_id),
    metric        TEXT NOT NULL,   -- e.g. 'LEL_PCT', 'PRESSURE', 'TEMPERATURE'
    value         DOUBLE PRECISION NOT NULL,
    status        TEXT,
    recorded_at   TIMESTAMPTZ NOT NULL
);
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'timescaledb') THEN
        PERFORM create_hypertable('sensor_reading', 'recorded_at', if_not_exists => TRUE);
    END IF;
END $$;
CREATE INDEX IF NOT EXISTS idx_sensor_reading_zone ON sensor_reading (zone_id, recorded_at DESC);

-- ---------------------------------------------------------------
-- maintenance_record: Agent C floor-risk input
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS maintenance_record (
    maintenance_id  SERIAL PRIMARY KEY,
    zone_id         TEXT NOT NULL REFERENCES zone(zone_id),
    sensor_id       TEXT,
    performed_by    TEXT NOT NULL,
    action          TEXT NOT NULL,
    outcome         TEXT,
    recorded_at     TIMESTAMPTZ NOT NULL
);

-- ---------------------------------------------------------------
-- compound_risk_event: orchestrator output (Agents A/B/C fusion)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS compound_risk_event (
    event_id      SERIAL PRIMARY KEY,
    zone_id       TEXT NOT NULL REFERENCES zone(zone_id),
    permit_id     INTEGER REFERENCES work_permit(permit_id),
    a_score       DOUBLE PRECISION NOT NULL,  -- Agent A telemetry score
    b_multiplier  DOUBLE PRECISION NOT NULL,  -- Agent B permit multiplier
    c_floor       DOUBLE PRECISION NOT NULL,  -- Agent C maintenance floor
    risk_score    DOUBLE PRECISION NOT NULL,  -- min(1.0, a_score*b_multiplier + c_floor)
    decision      TEXT,                       -- MONITOR | WARNING | ALERT | CRITICAL
    detected_at   TIMESTAMPTZ NOT NULL
);

-- ---------------------------------------------------------------
-- rag_match: links risk events to OISD/Factory Act regulatory citations
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS rag_match (
    match_id          SERIAL PRIMARY KEY,
    risk_event_id     INTEGER NOT NULL REFERENCES compound_risk_event(event_id),
    regulatory_ref    TEXT NOT NULL,   -- e.g. 'OISD 118 Sec 4.3'
    rule_summary      TEXT,
    similarity_score  DOUBLE PRECISION
);
