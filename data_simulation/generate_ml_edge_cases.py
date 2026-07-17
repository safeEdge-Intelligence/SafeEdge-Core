"""
SafeEdge Intelligence - ML Training Edge-Case Augmentation
============================================================
training_dataset.csv is built by backend_fastapi/app/scripts/build_training_dataset.py,
which joins per-ZONE aggregates (mean/count via groupby("zone_id")) onto
compound_risk_event.csv. That means every row sharing a zone_id shares the
exact same feature vector -- e.g. Zone C's 121 rows (a continuous 2-hour LEL
ramp) collapse to ONE feature vector but keep 3 different decision labels
(MONITOR/WARNING/CRITICAL), which is unlearnable and inflates train/test
metrics via duplicate-row leakage.

The correct fix is per-event (per-timestamp) feature engineering in
build_training_dataset.py itself -- not implemented here, by request: this
script instead adds row *volume* and *diversity* through the existing
per-zone-average pipeline, without modifying it. It does this by inventing
synthetic "training-only" zone_ids (EDGE_01..EDGE_16) that exist ONLY in
these seed CSVs -- never in the `zone` table, never loaded into Postgres --
each with internally CONSISTENT ambient readings (so, unlike Zone C, every
row a scenario contributes shares both its feature vector AND its label:
no internal contradiction) and a `decision` computed from the real
combined_score formula, not picked by hand.

    combined_score = min(1.0, a_score * b_multiplier + c_floor)
    a_score        = min(1.0, lel_pct / 25)   (rate_of_change = 0: single
                                                static snapshot per scenario)

Run from repo root:  python3 data_simulation/generate_ml_edge_cases.py
Then rebuild the training set and retrain:
    cd backend_fastapi
    python app/scripts/build_training_dataset.py
    python app/scripts/train_model.py
"""

import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEED_DIR = Path(__file__).parent / "db" / "seed"

# Continue the synthetic timeline well after the real 2h incident window
# (NOW = 2026-07-04T06:54:15Z in the other generators) so these rows are
# never mistaken for part of that incident.
SCENARIO_START = datetime(2026, 7, 5, 0, 0, 0, tzinfo=timezone.utc)
ROWS_PER_SCENARIO = 12
ROW_SPACING_MIN = 5

BASELINE_SCADA = {"temp": 65.0, "pres": 4.2, "vib": 2.5, "tank": 55.0, "volt": 415.0, "curr": 85.0, "flow": 120.0}


def combined_score(lel, b_multiplier, c_floor):
    a_score = max(0.0, min(1.0, lel / 25.0))
    return max(0.0, min(1.0, a_score * b_multiplier + c_floor))


def decision_for(score):
    if score >= 0.80:
        return "CRITICAL"
    if score >= 0.50:
        return "WARNING"
    return "MONITOR"


def scenario(zone_id, desc, lel, b_multiplier, c_floor, worker_count, alarm_count, critical_alarm_count,
             maintenance_count, cctv_counts, scada_overrides=None, scada_quality="GOOD",
             has_gas_sensor=True, sync_group=None):
    score = combined_score(lel, b_multiplier, c_floor)
    scada = {**BASELINE_SCADA, **(scada_overrides or {})}
    return {
        "zone_id": zone_id, "desc": desc, "lel": lel, "b_multiplier": b_multiplier, "c_floor": c_floor,
        "risk_score": round(score, 4), "decision": decision_for(score),
        "worker_count": worker_count, "alarm_count": alarm_count, "critical_alarm_count": critical_alarm_count,
        "maintenance_count": maintenance_count, "cctv_counts": cctv_counts, "scada": scada,
        "scada_quality": scada_quality,
        # has_gas_sensor=False: no sensor_reading row is written at all, so the pipeline's
        # fillna(0) silently treats "no sensor installed" identically to "measured 0%" --
        # a real blind spot, deliberately reproduced here rather than hidden.
        "has_gas_sensor": has_gas_sensor,
        # scenarios sharing a sync_group get the exact same block of timestamps, so their
        # rows are genuinely concurrent (simulating two zones critical at the same moment) --
        # this pipeline's features never reference other zones, so it doesn't change what the
        # model can learn, only what the raw compound_risk_event/demo data can represent.
        "sync_group": sync_group or zone_id,
    }


SCENARIOS = [
    scenario("EDGE_01", "hot_work + high gas + maintenance overlap -> CRITICAL", 15.0, 2.5, 0.15,
             worker_count=4, alarm_count=1, critical_alarm_count=1, maintenance_count=1,
             cctv_counts={"fire_smoke": 1, "person_detected": 2},
             scada_overrides={"temp": 68, "pres": 4.4, "vib": 3.2, "tank": 48, "volt": 412, "curr": 88, "flow": 115}),
    scenario("EDGE_02", "hot_work + low gas + maintenance overlap -> MONITOR (permit+maintenance alone isn't enough)",
             3.0, 2.5, 0.15, worker_count=3, alarm_count=0, critical_alarm_count=0, maintenance_count=1,
             cctv_counts={"person_detected": 1},
             scada_overrides={"temp": 64, "pres": 4.1, "vib": 2.4, "tank": 55, "volt": 414, "curr": 84, "flow": 118}),
    scenario("EDGE_03", "electrical permit + moderate gas, no maintenance -> WARNING", 10.0, 1.8, 0.05,
             worker_count=5, alarm_count=1, critical_alarm_count=0, maintenance_count=0,
             cctv_counts={"person_detected": 1},
             scada_overrides={"temp": 63, "pres": 4.2, "vib": 2.6, "tank": 52, "volt": 413, "curr": 86, "flow": 119}),
    scenario("EDGE_04", "no active permit but high gas -> CRITICAL (gas alone is enough given real danger)",
             22.0, 1.0, 0.05, worker_count=2, alarm_count=0, critical_alarm_count=0, maintenance_count=0,
             cctv_counts={"fire_smoke": 1}),
    scenario("EDGE_05", "fully quiet baseline -> MONITOR (all-zero edge case)", 0.5, 1.0, 0.05,
             worker_count=0, alarm_count=0, critical_alarm_count=0, maintenance_count=0, cctv_counts={}),
    scenario("EDGE_06", "extreme worker occupancy + PPE noise, low gas -> MONITOR (irrelevant-signal decoupling)",
             2.0, 1.0, 0.05, worker_count=40, alarm_count=0, critical_alarm_count=0, maintenance_count=0,
             cctv_counts={"ppe_violation": 5, "person_detected": 10}),
    scenario("EDGE_07", "expired permit, maintenance active alone -> MONITOR", 6.0, 1.0, 0.10,
             worker_count=3, alarm_count=0, critical_alarm_count=0, maintenance_count=1, cctv_counts={}),
    scenario("EDGE_08", "extreme scada ambient (temp/pressure/vibration) but low gas -> MONITOR (decoupling)",
             1.0, 1.0, 0.05, worker_count=2, alarm_count=0, critical_alarm_count=0, maintenance_count=0,
             cctv_counts={}, scada_overrides={"temp": 95, "pres": 9.8, "vib": 8.0, "tank": 20, "volt": 430, "curr": 110, "flow": 140}),
    scenario("EDGE_09", "multiple critical PLC alarms but low gas -> MONITOR (alarm-noise decoupling)",
             1.5, 1.0, 0.05, worker_count=4, alarm_count=5, critical_alarm_count=3, maintenance_count=0, cctv_counts={}),
    scenario("EDGE_10", "BAD-quality scada readings + hot work + moderate gas -> CRITICAL (data-quality robustness)",
             8.0, 2.5, 0.05, worker_count=3, alarm_count=0, critical_alarm_count=0, maintenance_count=0,
             cctv_counts={"person_detected": 1}, scada_quality="BAD"),
    scenario("EDGE_11", "gas exactly at the legacy 20% threshold, no permit -> CRITICAL (boundary)", 20.0, 1.0, 0.05,
             worker_count=2, alarm_count=0, critical_alarm_count=0, maintenance_count=0, cctv_counts={}),
    scenario("EDGE_12", "just below the WARNING boundary -> MONITOR (score 0.494)", 11.1, 1.0, 0.05,
             worker_count=2, alarm_count=0, critical_alarm_count=0, maintenance_count=0, cctv_counts={}),
    scenario("EDGE_13", "just above the WARNING boundary -> WARNING (score 0.502)", 11.3, 1.0, 0.05,
             worker_count=2, alarm_count=0, critical_alarm_count=0, maintenance_count=0, cctv_counts={}),
    scenario("EDGE_14", "saturated maximum -> CRITICAL (score clamped to 1.0)", 25.0, 2.5, 0.15,
             worker_count=6, alarm_count=2, critical_alarm_count=2, maintenance_count=1,
             cctv_counts={"fire_smoke": 2, "intrusion": 1},
             scada_overrides={"temp": 72, "pres": 4.6, "vib": 3.5, "tank": 45, "volt": 408, "curr": 92, "flow": 108}),
    scenario("EDGE_15", "electrical permit + maintenance overlap, moderate gas -> WARNING (score 0.798)",
             9.0, 1.8, 0.15, worker_count=4, alarm_count=1, critical_alarm_count=0, maintenance_count=1,
             cctv_counts={"person_detected": 1}),
    scenario("EDGE_16", "hot work permit alone at fairly low gas -> WARNING (score 0.55)", 5.0, 2.5, 0.05,
             worker_count=3, alarm_count=0, critical_alarm_count=0, maintenance_count=0, cctv_counts={}),

    # -- missing data vs. verified-zero --
    scenario("EDGE_17", "no gas sensor installed at all (missing data, not a zero reading) -> MONITOR "
             "(the pipeline's fillna(0) can't tell 'no data' from 'measured 0%' -- known blind spot)",
             0.0, 1.0, 0.05, worker_count=2, alarm_count=0, critical_alarm_count=0, maintenance_count=0,
             cctv_counts={}, has_gas_sensor=False),

    # -- simultaneous multi-zone incident (concurrent timestamps; doesn't add a learnable
    # feature dimension since rows never reference other zones, but does make the raw
    # compound_risk_event data support a "two zones critical at once" demo/heatmap case) --
    scenario("EDGE_18", "zone 1 of a simultaneous two-zone incident -> CRITICAL", 17.0, 2.5, 0.05,
             worker_count=4, alarm_count=1, critical_alarm_count=1, maintenance_count=0,
             cctv_counts={"fire_smoke": 1}, sync_group="SIMULTANEOUS_INCIDENT"),
    scenario("EDGE_19", "zone 2 of a simultaneous two-zone incident -> CRITICAL", 21.0, 1.8, 0.05,
             worker_count=3, alarm_count=1, critical_alarm_count=1, maintenance_count=0,
             cctv_counts={"fire_smoke": 1}, sync_group="SIMULTANEOUS_INCIDENT"),

    # -- permit expiring mid-window: same gas level, before vs. after expiry, as two
    # static zones (not one time-varying zone) so this doesn't reproduce the Zone C flaw --
    scenario("EDGE_20", "permit still active, gas=13% -> CRITICAL (score 1.0)", 13.0, 2.5, 0.05,
             worker_count=3, alarm_count=0, critical_alarm_count=0, maintenance_count=0, cctv_counts={}),
    scenario("EDGE_21", "same gas=13% moments after the permit expired -> WARNING (score 0.57, b_multiplier back to 1.0)",
             13.0, 1.0, 0.05, worker_count=3, alarm_count=0, critical_alarm_count=0, maintenance_count=0, cctv_counts={}),

    # -- physically-impossible sensor faults --
    scenario("EDGE_22", "gas sensor fault: impossible 140% LEL reading, no permit -> CRITICAL "
             "(clamps correctly, but a fault reading and a verified emergency currently produce an identical label)",
             140.0, 1.0, 0.05, worker_count=2, alarm_count=0, critical_alarm_count=0, maintenance_count=0, cctv_counts={}),
    scenario("EDGE_23", "gas sensor fault: impossible negative -8% LEL reading, no permit -> MONITOR (floor clamps to 0)",
             -8.0, 1.0, 0.05, worker_count=2, alarm_count=0, critical_alarm_count=0, maintenance_count=0, cctv_counts={}),
    scenario("EDGE_24", "pressure sensor fault: impossible negative reading, otherwise quiet zone -> MONITOR "
             "(pressure isn't part of the formula, so a nonsense value here must not affect the decision)",
             1.0, 1.0, 0.05, worker_count=2, alarm_count=0, critical_alarm_count=0, maintenance_count=0,
             cctv_counts={}, scada_overrides={"pres": -50.0}),
]


def read_csv(name):
    path = SEED_DIR / name
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        return list(reader), reader.fieldnames


def write_csv(name, fieldnames, rows):
    path = SEED_DIR / name
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def max_int(rows, field):
    values = [int(r[field]) for r in rows if r.get(field)]
    return max(values) if values else 0


def iso(dt):
    return dt.isoformat()


def main():
    cctv_rows, cctv_fields = read_csv("cctv_event.csv")
    alarm_rows, alarm_fields = read_csv("plc_alarm_event.csv")
    maint_rows, maint_fields = read_csv("maintenance_record.csv")
    risk_rows, risk_fields = read_csv("compound_risk_event.csv")

    if any(r["zone_id"].startswith("EDGE_") for r in risk_rows):
        raise SystemExit(
            "compound_risk_event.csv already contains EDGE_* synthetic rows -- "
            "this script isn't idempotent. Restore the seed CSVs from git before rerunning."
        )

    sensor_rows, sensor_fields = read_csv("sensor_reading.csv")
    scada_rows, scada_fields = read_csv("scada_tag_reading.csv")
    worker_loc_rows, worker_loc_fields = read_csv("worker_location.csv")

    next_cctv_id = max_int(cctv_rows, "event_id") + 1
    next_alarm_id = max_int(alarm_rows, "alarm_id") + 1
    next_maint_id = max_int(maint_rows, "maintenance_id") + 1
    next_risk_id = max_int(risk_rows, "event_id") + 1

    added = {"sensor_reading": 0, "scada_tag_reading": 0, "worker_location": 0, "plc_alarm_event": 0,
             "maintenance_record": 0, "cctv_event": 0, "compound_risk_event": 0}
    decision_counts = {"MONITOR": 0, "WARNING": 0, "CRITICAL": 0}

    ts_cursor = SCENARIO_START
    group_timestamps = {}  # sync_group -> list[datetime], shared by every scenario in that group

    def timestamps_for(sc):
        nonlocal ts_cursor
        group = sc["sync_group"]
        if group not in group_timestamps:
            block = [ts_cursor + timedelta(minutes=ROW_SPACING_MIN * i) for i in range(ROWS_PER_SCENARIO)]
            group_timestamps[group] = block
            ts_cursor += timedelta(minutes=ROW_SPACING_MIN * ROWS_PER_SCENARIO)
        return group_timestamps[group]

    for sc in SCENARIOS:
        zone = sc["zone_id"]
        short = zone.replace("EDGE_", "E")
        scenario_timestamps = timestamps_for(sc)
        first_ts = scenario_timestamps[0]

        # -- ambient rows, written ONCE per scenario, reused across its
        # ROWS_PER_SCENARIO timestamps via repeated inserts so per-zone
        # groupby counts land exactly on the numbers this scenario specifies.
        for metric, val in sc["scada"].items():
            scada_rows.append({
                "sensor_id": f"{metric.upper()}-{short}", "zone_id": zone,
                "value": val, "quality": sc["scada_quality"], "recorded_at": iso(first_ts),
            })
            added["scada_tag_reading"] += 1

        for i in range(sc["alarm_count"]):
            severity = "CRITICAL" if i < sc["critical_alarm_count"] else "WARNING"
            alarm_rows.append({
                "alarm_id": next_alarm_id, "zone_id": zone, "sensor_id": f"GAS-{short}",
                "alarm_type": "HIGH", "severity": severity,
                "message": f"Synthetic training alarm for {zone} ({sc['desc'][:60]})",
                "raised_at": iso(first_ts), "cleared_at": "", "acknowledged": "true",
            })
            next_alarm_id += 1
            added["plc_alarm_event"] += 1

        for i in range(sc["maintenance_count"]):
            maint_rows.append({
                "maintenance_id": next_maint_id, "zone_id": zone, "sensor_id": f"GAS-{short}",
                "performed_by": "Synthetic Training Technician",
                "action": f"Synthetic maintenance record for scenario: {sc['desc'][:80]}",
                "outcome": "N/A - synthetic training-only record", "recorded_at": iso(first_ts),
            })
            next_maint_id += 1
            added["maintenance_record"] += 1

        for event_type, count in sc["cctv_counts"].items():
            for _ in range(count):
                cctv_rows.append({
                    "event_id": next_cctv_id, "camera_id": f"CAM-{short}", "zone_id": zone,
                    "event_type": event_type.upper(), "confidence": 0.9, "recorded_at": iso(first_ts),
                    "details": f"Synthetic training event for scenario: {sc['desc'][:80]}",
                })
                next_cctv_id += 1
                added["cctv_event"] += 1

        for i in range(sc["worker_count"]):
            worker_loc_rows.append({
                "worker_id": f"TRAIN-{short}-{i:02d}", "zone_id": zone,
                "pos_x": 10.0, "pos_y": 10.0, "recorded_at": iso(first_ts),
            })
            added["worker_location"] += 1

        # -- one compound_risk_event per synthetic timestamp (plus a matching
        # sensor_reading row, unless has_gas_sensor is False), all sharing this
        # scenario's fixed lel/decision so the per-zone mean/label stay
        # internally consistent (unlike Zone C).
        for t in scenario_timestamps:
            if sc["has_gas_sensor"]:
                sensor_rows.append({
                    "sensor_id": f"GAS-{short}", "zone_id": zone, "metric": "LEL_PCT",
                    "value": sc["lel"], "status": "NORMAL" if sc["lel"] < 10 else "ELEVATED",
                    "recorded_at": iso(t),
                })
                added["sensor_reading"] += 1

            a_score = round(max(0.0, min(1.0, sc["lel"] / 25.0)), 4)
            risk_rows.append({
                "event_id": next_risk_id, "zone_id": zone, "permit_id": "",
                "a_score": a_score, "b_multiplier": sc["b_multiplier"], "c_floor": sc["c_floor"],
                "risk_score": sc["risk_score"], "decision": sc["decision"], "detected_at": iso(t),
            })
            next_risk_id += 1
            added["compound_risk_event"] += 1
            decision_counts[sc["decision"]] += 1

    write_csv("sensor_reading.csv", sensor_fields, sensor_rows)
    write_csv("scada_tag_reading.csv", scada_fields, scada_rows)
    write_csv("worker_location.csv", worker_loc_fields, worker_loc_rows)
    write_csv("plc_alarm_event.csv", alarm_fields, alarm_rows)
    write_csv("maintenance_record.csv", maint_fields, maint_rows)
    write_csv("cctv_event.csv", cctv_fields, cctv_rows)
    write_csv("compound_risk_event.csv", risk_fields, risk_rows)

    print(f"Added {len(SCENARIOS)} synthetic training-only zones ({ROWS_PER_SCENARIO} rows each):")
    for sc in SCENARIOS:
        print(f"  {sc['zone_id']:10s} lel={sc['lel']:5.1f}  score={sc['risk_score']:.3f}  {sc['decision']:8s}  {sc['desc']}")
    print("\nRows added per table:", added)
    print("New compound_risk_event decision counts (this run only):", decision_counts)
    print(f"\ncompound_risk_event.csv total rows now: {len(risk_rows)}")


if __name__ == "__main__":
    main()
