-- =============================================================
-- SafeEdge Intelligence -- SCADA / IoT Schema Extension
-- Covers Q2 "What data is used in these systems?" from the research
-- brief: Process Data, Control Data, Network Data, Historical/Alarm Data.
-- sensor_reading (LEL gas, used by Agent A) already exists in schema.sql --
-- this extension adds the OTHER process variables + control + network layers.
-- Run AFTER schema.sql and schema_extended.sql.
-- =============================================================

-- ---------------------------------------------------------------
-- iot_sensor: registry of every physical sensor beyond the gas/LEL ones
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS iot_sensor (
    sensor_id       TEXT PRIMARY KEY,       -- e.g. 'TEMP-A01', 'VIB-D01'
    zone_id         TEXT NOT NULL REFERENCES zone(zone_id),
    sensor_type     TEXT NOT NULL,          -- TEMPERATURE | PRESSURE | FLOW_RATE | VIBRATION | TANK_LEVEL | VOLTAGE | CURRENT
    unit            TEXT NOT NULL,          -- degC | bar | m3h | mms | pct | V | A
    install_location TEXT
);

-- ---------------------------------------------------------------
-- scada_tag_reading: TimescaleDB hypertable -- general process telemetry
-- (parallel to sensor_reading, which stays dedicated to LEL gas for Agent A)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS scada_tag_reading (
    sensor_id     TEXT NOT NULL REFERENCES iot_sensor(sensor_id),
    zone_id       TEXT NOT NULL REFERENCES zone(zone_id),
    value         DOUBLE PRECISION NOT NULL,
    quality       TEXT NOT NULL DEFAULT 'GOOD',   -- GOOD | BAD | UNCERTAIN (OPC-UA quality code)
    recorded_at   TIMESTAMPTZ NOT NULL
);
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'timescaledb') THEN
        PERFORM create_hypertable('scada_tag_reading', 'recorded_at', if_not_exists => TRUE);
    END IF;
END $$;
CREATE INDEX IF NOT EXISTS idx_scada_tag_zone ON scada_tag_reading (zone_id, recorded_at DESC);

-- ---------------------------------------------------------------
-- actuator_state: control data -- PLC-driven equipment state
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS actuator_state (
    actuator_id     TEXT NOT NULL,          -- e.g. 'V-12', 'PMP-02'
    zone_id         TEXT NOT NULL REFERENCES zone(zone_id),
    actuator_type   TEXT NOT NULL,          -- VALVE | PUMP | VFD | DAMPER
    state           TEXT NOT NULL,          -- OPEN | CLOSED | ON | OFF | FAULT
    commanded_by    TEXT NOT NULL,          -- PLC_AUTO | OPERATOR
    changed_at      TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (actuator_id, changed_at)
);

-- ---------------------------------------------------------------
-- plc_alarm_event: discrete alarm/event log from the SCADA historian
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS plc_alarm_event (
    alarm_id        SERIAL PRIMARY KEY,
    zone_id         TEXT NOT NULL REFERENCES zone(zone_id),
    sensor_id       TEXT,                   -- references iot_sensor or the gas sensor_id
    alarm_type      TEXT NOT NULL,          -- HIGH_HIGH | HIGH | LOW | LOW_LOW | COMM_FAIL
    severity        TEXT NOT NULL,          -- INFO | WARNING | CRITICAL
    message         TEXT NOT NULL,
    raised_at       TIMESTAMPTZ NOT NULL,
    cleared_at      TIMESTAMPTZ,
    acknowledged    BOOLEAN NOT NULL DEFAULT FALSE
);

-- ---------------------------------------------------------------
-- ot_network_log: sampled OT network traffic metadata (Modbus/OPC-UA/DNP3)
-- Supports the cyberattack-detection / anomaly-detection AI applications
-- named in the IIoT & SCADA security research (Q3).
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ot_network_log (
    packet_id       SERIAL PRIMARY KEY,
    protocol        TEXT NOT NULL,          -- MODBUS | OPC_UA | DNP3
    source_ip       TEXT NOT NULL,
    dest_ip         TEXT NOT NULL,
    function_code   TEXT NOT NULL,          -- e.g. 'READ_HOLDING_REGISTER', 'WRITE_COIL'
    zone_id         TEXT REFERENCES zone(zone_id),
    recorded_at     TIMESTAMPTZ NOT NULL,
    payload_summary TEXT,
    flagged_anomalous BOOLEAN NOT NULL DEFAULT FALSE
);
