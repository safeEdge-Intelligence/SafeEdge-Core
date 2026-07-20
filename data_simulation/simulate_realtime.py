import json
import csv
import time
import requests
from pathlib import Path
from datetime import datetime

# Configuration
API_BASE_URL = "http://localhost:8000/api/v1"
OUTPUT_DIR = Path(__file__).parent / "output"
SEED_DIR = Path(__file__).parent / "db" / "seed"
REQUESTS_PER_SECOND = 50.0  # Increased for faster simulation
DELAY = 1.0 / REQUESTS_PER_SECOND

# Map of file names to their corresponding endpoints and timestamp fields
FILE_CONFIG = {
    # JSON Files (SCADA)
    "scada_tag_reading.json": {
        "dir": OUTPUT_DIR,
        "endpoint": "/scada-readings",
        "time_field": "recorded_at",
        "format": "json"
    },
    "actuator_state.json": {
        "dir": OUTPUT_DIR,
        "endpoint": "/actuator-states",
        "time_field": "changed_at",
        "format": "json"
    },
    "plc_alarm_event.json": {
        "dir": OUTPUT_DIR,
        "endpoint": "/plc-alarms",
        "time_field": "raised_at",
        "format": "json"
    },
    "ot_network_log.json": {
        "dir": OUTPUT_DIR,
        "endpoint": "/network-logs",
        "time_field": "recorded_at",
        "format": "json"
    },
    # CSV Files (Core & Extended)
    "sensor_reading.csv": {
        "dir": SEED_DIR,
        "endpoint": "/sensor-readings",
        "time_field": "recorded_at",
        "format": "csv"
    },
    "cctv_event.csv": {
        "dir": SEED_DIR,
        "endpoint": "/cctv-events",
        "time_field": "recorded_at",
        "format": "csv"
    },
    "worker_location.csv": {
        "dir": SEED_DIR,
        "endpoint": "/worker-locations",
        "time_field": "recorded_at",
        "format": "csv"
    },
    "maintenance_record.csv": {
        "dir": SEED_DIR,
        "endpoint": "/maintenance-records",
        "time_field": "recorded_at",
        "format": "csv"
    }
}

def clean_payload(item):
    """Clean empty string values from CSVs to None so Pydantic parses them correctly."""
    cleaned = {}
    for k, v in item.items():
        if v == "":
            cleaned[k] = None
        else:
            cleaned[k] = v
    return cleaned

def load_and_combine_data():
    all_events = []
    
    for filename, config in FILE_CONFIG.items():
        filepath = config["dir"] / filename
        if not filepath.exists():
            print(f"Warning: {filename} not found in {config['dir']}.")
            continue
            
        with open(filepath, "r", encoding="utf-8") as f:
            if config["format"] == "json":
                data = json.load(f)
            else:
                reader = csv.DictReader(f)
                data = list(reader)
            
        for item in data:
            cleaned_item = clean_payload(item)
            
            # Skip rows without the requisite timestamp
            if not cleaned_item.get(config["time_field"]):
                continue
                
            all_events.append({
                "endpoint": config["endpoint"],
                "timestamp_str": cleaned_item[config["time_field"]],
                "payload": cleaned_item
            })
            
    # Parse timestamps for sorting
    for event in all_events:
        # Handle 'Z' or offset in ISO format
        time_str = event["timestamp_str"].replace("Z", "+00:00")
        event["timestamp"] = datetime.fromisoformat(time_str)
        
    # Sort chronologically
    all_events.sort(key=lambda x: x["timestamp"])
    return all_events

def run_simulation():
    events = load_and_combine_data()
    if not events:
        print("No data found. Exiting.")
        return
        
    print(f"Loaded {len(events)} events from across JSON (SCADA) and CSV (Sensors/CCTV/Workers).")
    
    # Print a summary of events by endpoint
    from collections import Counter
    counts = Counter([e["endpoint"] for e in events])
    print("\nEvent summary by type:")
    for endpoint, count in counts.items():
        print(f"  {endpoint}: {count}")
    
    print(f"\nThe timeline spans from {events[0]['timestamp_str']} to {events[-1]['timestamp_str']}")
    print("Starting real-time simulation...")
    print(f"Target rate: {REQUESTS_PER_SECOND} request(s) per second.")
    print("-" * 50)
    
    session = requests.Session()
    
    try:
        for idx, event in enumerate(events, 1):
            url = f"{API_BASE_URL}{event['endpoint']}"
            payload = event["payload"]
            
            try:
                response = session.post(url, json=payload)
                if response.status_code == 201:
                    print(f"[{idx}/{len(events)}] SUCCESS: POST {event['endpoint']} at {event['timestamp_str']}")
                else:
                    print(f"[{idx}/{len(events)}] FAILED: POST {event['endpoint']} - Status: {response.status_code} - {response.text}")
            except requests.exceptions.RequestException as e:
                print(f"[{idx}/{len(events)}] ERROR: Failed to connect to {url}. Is the FastAPI backend running?")
            
            time.sleep(DELAY)
            
    except KeyboardInterrupt:
        print("\nSimulation stopped by user.")
    
    print("-" * 50)
    print("Simulation finished.")

if __name__ == "__main__":
    run_simulation()
