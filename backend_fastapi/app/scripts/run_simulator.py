import time
import json
import requests
from pathlib import Path
from datetime import datetime, timezone

# Target FastAPI ingestion endpoint
API_URL = "http://localhost:8000/api/v1/scada-readings"  # Update path if your endpoint differs

# Path to your generated dummy data (adjust relative path as needed)
DATA_FILE = Path("../data_simulation/output/iot_sensor.json")  
# Fallback to look inside current directory if paths vary
ALT_DATA_FILE = Path("data_simulation/output/iot_sensor.json")

def load_simulation_data():
    """Loads pre-generated SCADA/IoT sensor dataset rows."""
    target_path = DATA_FILE if DATA_FILE.exists() else ALT_DATA_FILE
    
    if target_path.exists():
        print(f"Loading simulation data from: {target_path}")
        with open(target_path, "r") as f:
            return json.load(f)
    else:
        print("[WARNING] Pre-generated JSON file not found. Falling back to synthetic real-time stream generation.")
        return None

def generate_fallback_reading():
    """Generates a dynamic mock industrial sensor reading if no static file is present."""
    import random
    return {
        "zone_id": random.choice(["ZONE_A", "ZONE_B", "ZONE_C"]),
        "sensor_id": f"SENSOR_{random.randint(100, 200)}",
        "metric": "lel_pct",
        "reading_value": round(random.uniform(0.0, 18.0), 2),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

def run_simulator():
    print("==================================================")
    print("  SafeEdge Tier-1 Edge Gateway Simulator Active   ")
    print(f"  Target URL: {API_URL}")
    print("==================================================")
    
    data = load_simulation_data()
    
    index = 0
    try:
        while True:
            # Pick a payload from dataset or synthesize on the fly
            if data and isinstance(data, list):
                payload = data[index % len(data)]
                index += 1
            else:
                payload = generate_fallback_reading()
            
            # Send POST request to FastAPI backend
            try:
                response = requests.post(API_URL, json=payload, timeout=3)
                
                if response.status_code in [200, 201]:
                    print(f"[SUCCESS] Sent payload -> Status: {response.status_code} | Data: {payload}")
                else:
                    print(f"[SERVER ERROR] Status: {response.status_code} | Response: {response.text}")
                    
            except requests.exceptions.ConnectionError:
                print("[FATAL] Connection refused. Ensure your FastAPI backend is running on port 8000.")
            except requests.exceptions.Timeout:
                print("[TIMEOUT] Backend took too long to respond.")
                
            # Maintain real-time streaming pace (1 request per second)
            time.sleep(1.0)
            
    except KeyboardInterrupt:
        print("\nSimulator stopped by user. Shutting down Edge Gateway feed.")

if __name__ == "__main__":
    run_simulator()