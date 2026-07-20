import json
import time
import requests
from pathlib import Path
from datetime import datetime

# Configuration
API_BASE_URL = "http://localhost:8000/api/v1"
DATA_DIR = Path(__file__).parent / "output"
REQUESTS_PER_SECOND = 1.0  # e.g., 1 request per second
DELAY = 1.0 / REQUESTS_PER_SECOND

# Map of file names to their corresponding endpoints and timestamp fields
FILE_CONFIG = {
    "scada_tag_reading.json": {
        "endpoint": "/scada-readings",
        "time_field": "recorded_at"
    },
    "actuator_state.json": {
        "endpoint": "/actuator-states",
        "time_field": "changed_at"
    },
    "plc_alarm_event.json": {
        "endpoint": "/plc-alarms",
        "time_field": "raised_at"
    },
    "ot_network_log.json": {
        "endpoint": "/network-logs",
        "time_field": "recorded_at"
    }
}

def load_and_combine_data():
    all_events = []
    
    for filename, config in FILE_CONFIG.items():
        filepath = DATA_DIR / filename
        if not filepath.exists():
            print(f"Warning: {filename} not found in {DATA_DIR}. Make sure to run generate_scada_data.py first.")
            continue
            
        with open(filepath, "r") as f:
            data = json.load(f)
            
        for item in data:
            # Add metadata for the simulation loop
            all_events.append({
                "endpoint": config["endpoint"],
                "timestamp_str": item[config["time_field"]],
                "payload": item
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
        
    print(f"Loaded {len(events)} events. Starting real-time simulation...")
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
