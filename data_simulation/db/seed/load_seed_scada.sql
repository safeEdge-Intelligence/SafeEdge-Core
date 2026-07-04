-- =============================================================
-- SafeEdge Intelligence -- SCADA/IoT seed loader
-- Run AFTER schema.sql, schema_extended.sql, schema_scada.sql, and
-- seed/load_seed.sql (needs zone already populated).
-- Invoke with psql from the repo root, e.g.:
--   psql -d safeedge -f data_simulation/db/seed/load_seed_scada.sql
-- =============================================================

-- ---------------------------------------------------------------
-- iot_sensor (must precede scada_tag_reading: FK on sensor_id)
-- ---------------------------------------------------------------
\copy iot_sensor (sensor_id, zone_id, sensor_type, unit, install_location) FROM 'data_simulation/db/seed/iot_sensor.csv' WITH (FORMAT csv, HEADER true)

-- ---------------------------------------------------------------
-- scada_tag_reading
-- ---------------------------------------------------------------
\copy scada_tag_reading (sensor_id, zone_id, value, quality, recorded_at) FROM 'data_simulation/db/seed/scada_tag_reading.csv' WITH (FORMAT csv, HEADER true)

-- ---------------------------------------------------------------
-- actuator_state (no serial id, composite PK)
-- ---------------------------------------------------------------
\copy actuator_state (actuator_id, zone_id, actuator_type, state, commanded_by, changed_at) FROM 'data_simulation/db/seed/actuator_state.csv' WITH (FORMAT csv, HEADER true)

-- ---------------------------------------------------------------
-- plc_alarm_event (explicit alarm_id values from generator)
-- ---------------------------------------------------------------
\copy plc_alarm_event (alarm_id, zone_id, sensor_id, alarm_type, severity, message, raised_at, cleared_at, acknowledged) FROM 'data_simulation/db/seed/plc_alarm_event.csv' WITH (FORMAT csv, HEADER true)
SELECT setval(pg_get_serial_sequence('plc_alarm_event', 'alarm_id'), (SELECT MAX(alarm_id) FROM plc_alarm_event));

-- ---------------------------------------------------------------
-- ot_network_log (explicit packet_id values from generator)
-- ---------------------------------------------------------------
\copy ot_network_log (packet_id, protocol, source_ip, dest_ip, function_code, zone_id, recorded_at, payload_summary, flagged_anomalous) FROM 'data_simulation/db/seed/ot_network_log.csv' WITH (FORMAT csv, HEADER true)
SELECT setval(pg_get_serial_sequence('ot_network_log', 'packet_id'), (SELECT MAX(packet_id) FROM ot_network_log));
