-- =============================================================
-- SafeEdge Intelligence -- Schema Extension
-- Covers the remaining challenge areas from the original brief:
--   Geospatial Safety Heatmap, CCTV Analytics, Shift Handover,
--   Incident Pattern Intelligence (RAG grounding corpus)
-- Builds on schema.sql (zone, work_permit, etc. -- run schema.sql first)
-- =============================================================

-- ---------------------------------------------------------------
-- worker: personnel roster
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS worker (
    worker_id       TEXT PRIMARY KEY,      -- e.g. 'W-014'
    full_name       TEXT NOT NULL,
    role            TEXT NOT NULL,         -- Safety Officer | Floor Supervisor | Technician | Contractor
    assigned_zone_id TEXT REFERENCES zone(zone_id),
    ppe_required    TEXT NOT NULL DEFAULT 'Helmet,Vest,Goggles'
);

-- ---------------------------------------------------------------
-- worker_location: TimescaleDB hypertable -- feeds the geospatial heatmap
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS worker_location (
    worker_id     TEXT NOT NULL REFERENCES worker(worker_id),
    zone_id       TEXT NOT NULL REFERENCES zone(zone_id),
    pos_x         DOUBLE PRECISION NOT NULL,  -- local plant-grid coordinate (metres)
    pos_y         DOUBLE PRECISION NOT NULL,
    recorded_at   TIMESTAMPTZ NOT NULL
);
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'timescaledb') THEN
        PERFORM create_hypertable('worker_location', 'recorded_at', if_not_exists => TRUE);
    END IF;
END $$;
CREATE INDEX IF NOT EXISTS idx_worker_location_worker ON worker_location (worker_id, recorded_at DESC);

-- ---------------------------------------------------------------
-- cctv_event: AI-extracted video analytics events (Section: CCTV Analytics)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS cctv_event (
    event_id        SERIAL PRIMARY KEY,
    camera_id       TEXT NOT NULL,
    zone_id         TEXT NOT NULL REFERENCES zone(zone_id),
    event_type      TEXT NOT NULL,   -- PPE_VIOLATION | INTRUSION | FIRE_SMOKE | PERSON_DETECTED
    confidence      DOUBLE PRECISION NOT NULL,
    recorded_at     TIMESTAMPTZ NOT NULL,
    details         TEXT
);

-- ---------------------------------------------------------------
-- shift_log: structured shift handover records (human-factor data)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS shift_log (
    shift_log_id      SERIAL PRIMARY KEY,
    zone_id           TEXT NOT NULL REFERENCES zone(zone_id),
    operator_name     TEXT NOT NULL,
    shift_start       TIMESTAMPTZ NOT NULL,
    shift_end         TIMESTAMPTZ NOT NULL,
    equipment_status  TEXT NOT NULL,
    safety_observations TEXT,
    handover_notes    TEXT
);

-- ---------------------------------------------------------------
-- near_miss_report: for Incident Pattern Intelligence RAG grounding
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS near_miss_report (
    report_id       SERIAL PRIMARY KEY,
    zone_id         TEXT NOT NULL REFERENCES zone(zone_id),
    reported_by     TEXT NOT NULL,
    reported_at     TIMESTAMPTZ NOT NULL,
    category        TEXT NOT NULL,   -- GAS_LEAK | PERMIT_CONFLICT | PPE | EQUIPMENT_FAILURE
    description     TEXT NOT NULL,
    severity        TEXT NOT NULL    -- LOW | MEDIUM | HIGH
);

-- ---------------------------------------------------------------
-- incident_report: historical incident corpus for RAG (regulatory pattern matching)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS incident_report (
    incident_id      SERIAL PRIMARY KEY,
    zone_id          TEXT REFERENCES zone(zone_id),
    occurred_at      TIMESTAMPTZ NOT NULL,
    title            TEXT NOT NULL,
    description      TEXT NOT NULL,
    root_cause       TEXT NOT NULL,
    regulatory_ref   TEXT,           -- e.g. 'OISD 118 Sec 4.3'
    severity         TEXT NOT NULL   -- MINOR | MAJOR | FATAL
);
