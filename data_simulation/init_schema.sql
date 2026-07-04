-- File: data_simulation/init_schema.sql

-- 1. Plant Zones Table
-- This is the spatial anchor for both your permits and Dev 1's sensors.
CREATE TABLE IF NOT EXISTS plant_zones (
    zone_id VARCHAR(50) PRIMARY KEY,
    zone_name VARCHAR(100) NOT NULL,
    risk_classification VARCHAR(20) -- e.g., 'High-Hazard', 'Storage', 'Process'
);

-- 2. Permit-to-Work (PTW) Table
-- Tracks active dangerous operations. This feeds into your B_multiplier.
CREATE TABLE IF NOT EXISTS work_permits (
    permit_id SERIAL PRIMARY KEY,
    zone_id VARCHAR(50) REFERENCES plant_zones(zone_id) ON DELETE CASCADE,
    permit_type VARCHAR(50) NOT NULL, -- e.g., 'Hot Work', 'Confined Space', 'Electrical'
    status VARCHAR(20) DEFAULT 'Pending', -- e.g., 'Pending', 'Active', 'Closed'
    valid_from TIMESTAMP NOT NULL,
    valid_until TIMESTAMP NOT NULL,
    hazard_description TEXT
);

-- 3. Shift Handover Logs Table
-- This is where your NLP engine will hunt for hidden risks in the text.
CREATE TABLE IF NOT EXISTS shift_handovers (
    handover_id SERIAL PRIMARY KEY,
    zone_id VARCHAR(50) REFERENCES plant_zones(zone_id) ON DELETE CASCADE,
    outgoing_operator VARCHAR(100),
    incoming_operator VARCHAR(100),
    handover_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    operator_remarks TEXT, -- The free-text target for your NLP script
    active_deviations TEXT
);

-- 4. Maintenance Records Table
-- Tracks routine work that isn't a strict permit, feeding your C_floor ambient risk.
CREATE TABLE IF NOT EXISTS maintenance_records (
    record_id SERIAL PRIMARY KEY,
    zone_id VARCHAR(50) REFERENCES plant_zones(zone_id) ON DELETE CASCADE,
    equipment_tag VARCHAR(50),
    activity_type VARCHAR(100),
    is_critical_path BOOLEAN DEFAULT FALSE,
    status VARCHAR(20) DEFAULT 'In Progress'
);