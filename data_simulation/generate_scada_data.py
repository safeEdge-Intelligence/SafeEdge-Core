"""
SafeEdge Intelligence - SCADA / IoT Data Generator
====================================================
Fills the gap the core dataset left open: the core generator only
produces LEL gas telemetry (sensor_reading), which is all Agent A needs.
This script adds the rest of what a real SCADA/IIoT stack produces
(Q2 of the research brief):

  - Process Data   -> iot_sensor + scada_tag_reading
                      (temperature, pressure, flow rate, vibration,
                       tank level, voltage, current)
  - Control Data   -> actuator_state (valves, pumps, VFDs)
  - Alarm/Event    -> plc_alarm_event (historian-style discrete alarms)
  - Network Data   -> ot_network_log (Modbus/OPC-UA/DNP3 traffic sample,
                       including one flagged anomalous packet for the
                       cyberattack-detection angle)

Ties into the existing story:
  - Zone D gets a slow vibration drift -> HIGH alarm, matching its
    existing maintenance_record ("bearing lubrication").
  - Zone C's gas event does NOT get a legacy PLC alarm (it never reaches
    the 20% LEL hard threshold) -- this is intentional and reinforces
    the false-negative narrative: the SCADA historian itself stays
    silent, which is exactly the gap SafeEdge's compound scoring closes.

NOTE: NOW is pinned to the timeline already established by the rest of
the mock dataset (matches the previously-generated cctv_event / shift_log
/ worker_location 2026-07-04 window) instead of datetime.now(), so this
script is reproducible byte-for-byte across runs.
"""

import json
import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

random.seed(21)

OUT_DIR = Path(__file__).parent / "output"
OUT_DIR.mkdir(exist_ok=True)

NOW = datetime(2026, 7, 4, 6, 54, 15, tzinfo=timezone.utc)
SIM_START = NOW - timedelta(hours=2)
INTERVAL_SEC = 30  # process telemetry sampling cadence

ZONES = ["ZONE_A", "ZONE_B", "ZONE_C", "ZONE_D", "ZONE_E", "ZONE_F"]

# -----------------------------------------------------------------
# 1. IOT_SENSOR REGISTRY
#    Each zone gets a realistic mix of process sensors. Zone F
#    (Electrical Substation) gets voltage/current instead of
#    process-fluid sensors.
# -----------------------------------------------------------------
iot_sensors = []

def add_sensor(sid, zid, stype, unit, loc):
    iot_sensors.append({"sensor_id": sid, "zone_id": zid, "sensor_type": stype, "unit": unit, "install_location": loc})

PROCESS_ZONES = ["ZONE_A", "ZONE_B", "ZONE_C", "ZONE_D", "ZONE_E"]
for z in PROCESS_ZONES:
    zc = z[-1]
    add_sensor(f"TEMP-{zc}01", z, "TEMPERATURE", "degC", f"{z} main line")
    add_sensor(f"PRES-{zc}01", z, "PRESSURE", "bar", f"{z} header")
    add_sensor(f"FLOW-{zc}01", z, "FLOW_RATE", "m3h", f"{z} inlet")
    add_sensor(f"VIB-{zc}01", z, "VIBRATION", "mms", f"{z} rotating equipment")
    add_sensor(f"TANK-{zc}01", z, "TANK_LEVEL", "pct", f"{z} storage vessel")

add_sensor("VOLT-F01", "ZONE_F", "VOLTAGE", "V", "Substation bus bar")
add_sensor("CURR-F01", "ZONE_F", "CURRENT", "A", "Substation feeder")

# Baseline operating ranges per sensor type: (center, noise_amplitude)
BASELINE = {
    "TEMPERATURE": (65.0, 2.0),
    "PRESSURE": (4.2, 0.15),
    "FLOW_RATE": (120.0, 5.0),
    "VIBRATION": (2.5, 0.3),
    "TANK_LEVEL": (55.0, 3.0),
    "VOLTAGE": (415.0, 3.0),
    "CURRENT": (85.0, 4.0),
}

# -----------------------------------------------------------------
# 2. SCADA_TAG_READING (time series)
#    Zone D vibration gets an upward drift (bearing degradation,
#    consistent with its existing maintenance_record entry).
# -----------------------------------------------------------------
n_steps = int((NOW - SIM_START).total_seconds() // INTERVAL_SEC)
scada_readings = []

for step in range(n_steps + 1):
    t = SIM_START + timedelta(seconds=step * INTERVAL_SEC)
    frac = step / max(1, n_steps)
    for s in iot_sensors:
        center, noise = BASELINE[s["sensor_type"]]
        value = center + random.uniform(-noise, noise)

        # Zone D vibration: slow linear drift from baseline up to +65% by end of window
        if s["sensor_id"] == "VIB-D01":
            value = center * (1.0 + 0.65 * frac) + random.uniform(-noise, noise)

        quality = "GOOD"
        if random.random() < 0.003:  # rare sensor glitch
            quality = random.choice(["BAD", "UNCERTAIN"])

        scada_readings.append({
            "sensor_id": s["sensor_id"], "zone_id": s["zone_id"],
            "value": round(value, 2), "quality": quality, "recorded_at": t,
        })

# -----------------------------------------------------------------
# 3. ACTUATOR_STATE
#    Includes V-12 (Zone C, referenced in shift_log/maintenance_record)
#    toggling CLOSED for inspection then back to OPEN.
# -----------------------------------------------------------------
actuator_defs = [
    ("V-01", "ZONE_A", "VALVE"), ("PMP-01", "ZONE_A", "PUMP"),
    ("V-05", "ZONE_B", "VALVE"),
    ("V-12", "ZONE_C", "VALVE"),  # the one under maintenance in the core dataset
    ("PMP-02", "ZONE_D", "PUMP"),
    ("VFD-01", "ZONE_E", "VFD"),
    ("DMP-01", "ZONE_F", "DAMPER"),
]

actuator_states = []
for aid, zid, atype in actuator_defs:
    default_state = "OPEN" if atype in ("VALVE", "DAMPER") else "ON"
    actuator_states.append({
        "actuator_id": aid, "zone_id": zid, "actuator_type": atype,
        "state": default_state, "commanded_by": "PLC_AUTO", "changed_at": SIM_START,
    })

# V-12 goes CLOSED for the maintenance window, then back OPEN (matches
# maintenance_record's "Routine valve inspection" for Zone C)
actuator_states.append({
    "actuator_id": "V-12", "zone_id": "ZONE_C", "actuator_type": "VALVE",
    "state": "CLOSED", "commanded_by": "OPERATOR",
    "changed_at": SIM_START + timedelta(minutes=10),
})
actuator_states.append({
    "actuator_id": "V-12", "zone_id": "ZONE_C", "actuator_type": "VALVE",
    "state": "OPEN", "commanded_by": "OPERATOR",
    "changed_at": SIM_START + timedelta(minutes=55),
})

# -----------------------------------------------------------------
# 4. PLC_ALARM_EVENT
#    Zone D vibration crosses HIGH as it drifts up. Zone C's gas
#    event deliberately produces NO legacy alarm here (it never
#    reaches the hard 20% LEL cutoff) -- the SCADA historian itself
#    stays silent, which is the whole point of the compound scoring
#    engine.
# -----------------------------------------------------------------
alarms = []
aid_counter = 1

vib_high_threshold = BASELINE["VIBRATION"][0] * 1.4
vib_readings_d = [r for r in scada_readings if r["sensor_id"] == "VIB-D01"]
crossed = False
for r in vib_readings_d:
    if not crossed and r["value"] >= vib_high_threshold:
        alarms.append({
            "alarm_id": aid_counter, "zone_id": "ZONE_D", "sensor_id": "VIB-D01",
            "alarm_type": "HIGH", "severity": "WARNING",
            "message": f"Vibration on rotating equipment exceeded {vib_high_threshold:.1f} mm/s - bearing wear suspected",
            "raised_at": r["recorded_at"], "cleared_at": None, "acknowledged": True,
        })
        aid_counter += 1
        crossed = True

# A routine, self-clearing tank-level LOW in Zone B (background realism)
tank_b_low_time = SIM_START + timedelta(hours=1, minutes=5)
alarms.append({
    "alarm_id": aid_counter, "zone_id": "ZONE_B", "sensor_id": "TANK-B01",
    "alarm_type": "LOW", "severity": "INFO",
    "message": "Storage tank level dropped below 50% during scheduled offtake",
    "raised_at": tank_b_low_time, "cleared_at": tank_b_low_time + timedelta(minutes=18),
    "acknowledged": True,
})
aid_counter += 1

# -----------------------------------------------------------------
# 5. OT_NETWORK_LOG
#    Mostly routine Modbus/OPC-UA polling traffic, plus one flagged
#    anomalous write command -- an unscheduled WRITE_COIL to Zone C's
#    valve actuator during the gas event window, the kind of weak
#    signal the IIoT/SCADA security research calls out as a stealthy
#    manipulation pattern.
# -----------------------------------------------------------------
network_log = []
pid = 1
PROTOCOLS = ["MODBUS", "OPC_UA", "DNP3"]
FUNC_CODES = {
    "MODBUS": ["READ_HOLDING_REGISTER", "READ_COIL", "WRITE_SINGLE_REGISTER"],
    "OPC_UA": ["READ_NODE", "SUBSCRIBE", "BROWSE"],
    "DNP3": ["READ_CLASS_0", "READ_CLASS_1", "CONFIRM"],
}
PLC_IPS = {z: f"10.10.{i+1}.10" for i, z in enumerate(ZONES)}
HISTORIAN_IP = "10.10.0.5"

# Background routine polling, sampled every 5 minutes across the window
poll_steps = int((NOW - SIM_START).total_seconds() // 300)
for step in range(poll_steps + 1):
    t = SIM_START + timedelta(seconds=step * 300)
    for z in ZONES:
        proto = random.choice(PROTOCOLS)
        network_log.append({
            "packet_id": pid, "protocol": proto,
            "source_ip": HISTORIAN_IP, "dest_ip": PLC_IPS[z],
            "function_code": random.choice(FUNC_CODES[proto]),
            "zone_id": z, "recorded_at": t,
            "payload_summary": "Routine historian poll cycle",
            "flagged_anomalous": False,
        })
        pid += 1

# The flagged anomalous packet - unscheduled write during the Zone C event
anomaly_time = NOW - timedelta(minutes=15)
network_log.append({
    "packet_id": pid, "protocol": "MODBUS",
    "source_ip": "10.10.99.7",  # unrecognized source, outside the historian range
    "dest_ip": PLC_IPS["ZONE_C"],
    "function_code": "WRITE_SINGLE_REGISTER",
    "zone_id": "ZONE_C", "recorded_at": anomaly_time,
    "payload_summary": "Unscheduled write to valve actuator register from unrecognized source IP during active gas event",
    "flagged_anomalous": True,
})

# -----------------------------------------------------------------
# SERIALIZATION
# -----------------------------------------------------------------
def iso(dt):
    return dt.isoformat() if dt else None

def sql_val(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, datetime):
        return f"'{v.isoformat()}'"
    return "'" + str(v).replace("'", "''") + "'"

def write_csv(name, rows, fieldnames):
    with open(OUT_DIR / f"{name}.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (iso(v) if isinstance(v, datetime) else v) for k, v in row.items()})

def write_json(name, rows):
    with open(OUT_DIR / f"{name}.json", "w") as f:
        json.dump([{k: (iso(v) if isinstance(v, datetime) else v) for k, v in row.items()} for row in rows],
                   f, indent=2)

write_csv("iot_sensor", iot_sensors, ["sensor_id", "zone_id", "sensor_type", "unit", "install_location"])
write_json("iot_sensor", iot_sensors)

write_csv("scada_tag_reading", scada_readings, ["sensor_id", "zone_id", "value", "quality", "recorded_at"])
write_json("scada_tag_reading", scada_readings)

write_csv("actuator_state", actuator_states, ["actuator_id", "zone_id", "actuator_type", "state", "commanded_by", "changed_at"])
write_json("actuator_state", actuator_states)

write_csv("plc_alarm_event", alarms, ["alarm_id", "zone_id", "sensor_id", "alarm_type", "severity",
                                        "message", "raised_at", "cleared_at", "acknowledged"])
write_json("plc_alarm_event", alarms)

write_csv("ot_network_log", network_log, ["packet_id", "protocol", "source_ip", "dest_ip", "function_code",
                                            "zone_id", "recorded_at", "payload_summary", "flagged_anomalous"])
write_json("ot_network_log", network_log)

# -----------------------------------------------------------------
# seed_data_scada.sql
# -----------------------------------------------------------------
lines = ["-- SafeEdge Intelligence - SCADA/IoT Seed Data (auto-generated)", ""]

lines.append("-- iot_sensor")
for s in iot_sensors:
    lines.append(f"INSERT INTO iot_sensor (sensor_id, zone_id, sensor_type, unit, install_location) VALUES "
                 f"({sql_val(s['sensor_id'])}, {sql_val(s['zone_id'])}, {sql_val(s['sensor_type'])}, "
                 f"{sql_val(s['unit'])}, {sql_val(s['install_location'])});")

lines.append("\n-- scada_tag_reading (bulk)")
for r in scada_readings:
    lines.append(f"INSERT INTO scada_tag_reading (sensor_id, zone_id, value, quality, recorded_at) VALUES "
                 f"({sql_val(r['sensor_id'])}, {sql_val(r['zone_id'])}, {sql_val(r['value'])}, "
                 f"{sql_val(r['quality'])}, {sql_val(r['recorded_at'])});")

lines.append("\n-- actuator_state")
for a in actuator_states:
    lines.append(f"INSERT INTO actuator_state (actuator_id, zone_id, actuator_type, state, commanded_by, changed_at) VALUES "
                 f"({sql_val(a['actuator_id'])}, {sql_val(a['zone_id'])}, {sql_val(a['actuator_type'])}, "
                 f"{sql_val(a['state'])}, {sql_val(a['commanded_by'])}, {sql_val(a['changed_at'])});")

lines.append("\n-- plc_alarm_event")
for al in alarms:
    lines.append(f"INSERT INTO plc_alarm_event (alarm_id, zone_id, sensor_id, alarm_type, severity, message, "
                 f"raised_at, cleared_at, acknowledged) VALUES "
                 f"({sql_val(al['alarm_id'])}, {sql_val(al['zone_id'])}, {sql_val(al['sensor_id'])}, "
                 f"{sql_val(al['alarm_type'])}, {sql_val(al['severity'])}, {sql_val(al['message'])}, "
                 f"{sql_val(al['raised_at'])}, {sql_val(al['cleared_at'])}, {sql_val(al['acknowledged'])});")
lines.append("SELECT setval('plc_alarm_event_alarm_id_seq', (SELECT MAX(alarm_id) FROM plc_alarm_event));")

lines.append("\n-- ot_network_log")
for n in network_log:
    lines.append(f"INSERT INTO ot_network_log (packet_id, protocol, source_ip, dest_ip, function_code, zone_id, "
                 f"recorded_at, payload_summary, flagged_anomalous) VALUES "
                 f"({sql_val(n['packet_id'])}, {sql_val(n['protocol'])}, {sql_val(n['source_ip'])}, "
                 f"{sql_val(n['dest_ip'])}, {sql_val(n['function_code'])}, {sql_val(n['zone_id'])}, "
                 f"{sql_val(n['recorded_at'])}, {sql_val(n['payload_summary'])}, {sql_val(n['flagged_anomalous'])});")
lines.append("SELECT setval('ot_network_log_packet_id_seq', (SELECT MAX(packet_id) FROM ot_network_log));")

with open(OUT_DIR / "seed_data_scada.sql", "w") as f:
    f.write("\n".join(lines) + "\n")

# -----------------------------------------------------------------
# Summary
# -----------------------------------------------------------------
summary = {
    "iot_sensors_registered": len(iot_sensors),
    "scada_tag_readings": len(scada_readings),
    "actuator_state_events": len(actuator_states),
    "plc_alarm_events": len(alarms),
    "ot_network_packets": len(network_log),
    "flagged_anomalous_packets": sum(1 for n in network_log if n["flagged_anomalous"]),
    "narrative_notes": {
        "zone_d_vibration": "Linear drift injected on VIB-D01 crossing HIGH threshold - matches existing maintenance_record for Zone D",
        "zone_c_valve": "V-12 actuator CLOSED for inspection window then re-OPENED - matches maintenance_record + shift_log for Zone C",
        "zone_c_gas_event": "Deliberately produces NO plc_alarm_event - legacy SCADA historian stays silent below 20% LEL, reinforcing the false-negative narrative that SafeEdge's compound score closes",
        "network_anomaly": "One flagged WRITE_SINGLE_REGISTER from an unrecognized source IP to the Zone C PLC during the gas event - supports the AI cyberattack-detection angle from the research brief",
    },
}
with open(OUT_DIR / "summary_scada.json", "w") as f:
    json.dump(summary, f, indent=2)

print(json.dumps(summary, indent=2))
print(f"\nAll SCADA/IoT files written to: {OUT_DIR}")
