import joblib
import pandas as pd
from fastapi import FastAPI
from src.schemas import TripRequest, TripResponse
from src.pricing import calculate_trip_fare
from src.fuel_monitor import check_fuel_safety

app = FastAPI(title="MetroGo AI Transit & GPS Fuel-Safety API", version="3.1.0")
eta_model = joblib.load("src/eta_model.pkl")

@app.get("/health")
def health_check():
    return {"status": "online", "model": "RandomForestRegressor", "gps_fuel_safety": "enabled"}

@app.post("/predict-trip", response_model=TripResponse)
def predict_trip(trip: TripRequest):
    features = pd.DataFrame(
        [[trip.distance_km, trip.hour_of_day, trip.is_raining]],
        columns=["distance_km", "hour_of_day", "is_raining"]
    )
    predicted_mins = float(eta_model.predict(features)[0])

    avg_speed_kmh = trip.distance_km / (predicted_mins / 60.0)
    if avg_speed_kmh < 18:
        traffic = "Heavy Traffic"
    elif avg_speed_kmh < 28:
        traffic = "Moderate"
    else:
        traffic = "Clear"

    total_fare, breakdown = calculate_trip_fare(
        trip.distance_km,
        predicted_mins,
        trip.hour_of_day,
        trip.is_raining,
        trip.transport_mode
    )

    fuel_status = check_fuel_safety(
        distance_km=trip.distance_km,
        predicted_mins=predicted_mins,
        fuel_liters_left=trip.fuel_liters_left,
        km_per_liter=trip.km_per_liter or 10.0,
        route_corridor=trip.route_corridor or "Rumuokoro -> Garrison",
        current_lat=trip.current_lat or 4.8678,
        current_lon=trip.current_lon or 7.0014
    )

    return TripResponse(
        estimated_duration_mins=round(predicted_mins, 1),
        total_fare_ngn=total_fare,
        traffic_condition=traffic,
        fare_breakdown=breakdown,
        fuel_alert=fuel_status
    )
