-- =============================================================
-- SafeEdge Intelligence -- Seed loader
-- Run AFTER schema.sql and schema_extended.sql have been applied.
-- Invoke with psql from the repo root, e.g.:
--   psql -d safeedge -f data_simulation/db/seed/load_seed.sql
-- Uses \copy (client-side) so no server-side file access is required.
-- =============================================================

-- ---------------------------------------------------------------
-- zone reference data
-- Only ZONE_A (Coke Oven Battery) and ZONE_C (Gas Recovery Unit) have
-- names evidenced in the mock data (near_miss_report, shift_log,
-- cctv_event). ZONE_B/D/E/F are placeholders pending real naming.
-- ---------------------------------------------------------------
INSERT INTO zone (zone_id, zone_name, description) VALUES
    ('ZONE_A', 'Coke Oven Battery', 'Evidenced by near_miss_report #3'),
    ('ZONE_B', 'Zone B', 'Placeholder name -- not evidenced in mock data'),
    ('ZONE_C', 'Gas Recovery Unit', 'Evidenced by shift_log #3 and cctv_event #19/#20'),
    ('ZONE_D', 'Zone D', 'Placeholder name -- not evidenced in mock data'),
    ('ZONE_E', 'Zone E', 'Placeholder name -- not evidenced in mock data'),
    ('ZONE_F', 'Zone F', 'Placeholder name -- not evidenced in mock data')
ON CONFLICT (zone_id) DO NOTHING;

-- ---------------------------------------------------------------
-- worker (must precede worker_location: FK on worker_id)
-- ---------------------------------------------------------------
\copy worker (worker_id, full_name, role, assigned_zone_id, ppe_required) FROM 'data_simulation/db/seed/worker.csv' WITH (FORMAT csv, HEADER true)

-- ---------------------------------------------------------------
-- worker_location
-- ---------------------------------------------------------------
\copy worker_location (worker_id, zone_id, pos_x, pos_y, recorded_at) FROM 'data_simulation/db/seed/worker_location.csv' WITH (FORMAT csv, HEADER true)

-- ---------------------------------------------------------------
-- cctv_event (explicit event_id values from mock data)
-- ---------------------------------------------------------------
\copy cctv_event (event_id, camera_id, zone_id, event_type, confidence, recorded_at, details) FROM 'data_simulation/db/seed/cctv_event.csv' WITH (FORMAT csv, HEADER true)
SELECT setval(pg_get_serial_sequence('cctv_event', 'event_id'), (SELECT MAX(event_id) FROM cctv_event));

-- ---------------------------------------------------------------
-- shift_log (explicit shift_log_id values from mock data)
-- ---------------------------------------------------------------
\copy shift_log (shift_log_id, zone_id, operator_name, shift_start, shift_end, equipment_status, safety_observations, handover_notes) FROM 'data_simulation/db/seed/shift_log.csv' WITH (FORMAT csv, HEADER true)
SELECT setval(pg_get_serial_sequence('shift_log', 'shift_log_id'), (SELECT MAX(shift_log_id) FROM shift_log));

-- ---------------------------------------------------------------
-- near_miss_report (explicit report_id values from mock data)
-- ---------------------------------------------------------------
\copy near_miss_report (report_id, zone_id, reported_by, reported_at, category, description, severity) FROM 'data_simulation/db/seed/near_miss_report.csv' WITH (FORMAT csv, HEADER true)
SELECT setval(pg_get_serial_sequence('near_miss_report', 'report_id'), (SELECT MAX(report_id) FROM near_miss_report));

-- NOTE: incident_report is intentionally left empty. summary_extended.json
-- claims 3 historical_incident_reports, but no incident_report CSV was
-- provided in the mock dataset -- see validation report.
