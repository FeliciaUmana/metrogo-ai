from fastapi.testclient import TestClient
from src.api import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "online"

def test_valid_trip_and_fuel_alert():
    payload = {
        "distance_km": 14.0,
        "hour_of_day": 17,
        "is_raining": 1,
        "route_corridor": "Airport Road -> Rumuola",
        "fuel_liters_left": 1.8
    }
    response = client.post("/predict-trip", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["estimated_duration_mins"] > 0
    assert data["fare_breakdown"]["surge_multiplier"] == 1.25
    assert data["fuel_alert"]["is_low_fuel"] is True
    assert data["fuel_alert"]["play_audio_chime"] is True

def test_invalid_negative_distance():
    payload = {"distance_km": -5.0, "hour_of_day": 12, "is_raining": 0}
    response = client.post("/predict-trip", json=payload)
    assert response.status_code == 422
