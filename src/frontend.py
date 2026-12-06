import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import streamlit.components.v1 as components
import requests
import joblib
import pandas as pd
from src.pricing import calculate_trip_fare
from src.fuel_monitor import check_fuel_safety

st.set_page_config(page_title="MetroGo AI", layout="wide")
st.title("MetroGo: AI Transit ETA, Fare & GPS Fuel-Safety Co-Pilot")

@st.cache_resource
def load_local_model():
    return joblib.load("src/eta_model.pkl")

PH_LANDMARKS = {
    "Rumuokoro Roundabout": (4.8678, 7.0014),
    "Eleme Junction": (4.8515, 7.0650),
    "Garrison / Aba Road": (4.8056, 7.0085),
    "Choba (East-West Road)": (4.8942, 6.9125),
    "Airport Road (Rukpokwu)": (4.9021, 6.9982),
    "Peter Odili Road": (4.8124, 7.0432),
    "Trans-Amadi Layout": (4.8165, 7.0310),
    "GRA Phase 2 (Tombia St)": (4.8218, 6.9945),
}

col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Trip, GPS & Vehicle Details")
    current_spot = st.selectbox("Current GPS Location (Port Harcourt)", list(PH_LANDMARKS.keys()))
    curr_lat, curr_lon = PH_LANDMARKS[current_spot]

    corridor = st.selectbox("Destination Route Corridor", [
        "Rumuokoro -> Garrison",
        "Choba -> Eleme Junction",
        "Mile 1 -> GRA Phase 2",
        "Airport Road -> Rumuola",
        "Woji -> Trans-Amadi",
        "Rumuokwuta -> Oil Mill Market",
        "Eleme Junction -> Onne Port",
        "Ada George -> Peter Odili Road"
    ])
    distance = st.slider("Trip Distance (km)", 0.5, 50.0, 18.0)
    hour = st.slider("Departure Hour (0 - 23)", 0, 23, 17)
    rain_choice = st.radio("Weather Condition", ["Clear / Dry", "Raining"])
    is_raining = 1 if rain_choice == "Raining" else 0
    fuel_left = st.number_input("Fuel Remaining in Tank (Liters)", min_value=0.0, max_value=100.0, value=2.0, step=0.5)
    calculate = st.button("Calculate ETA, Fare & Nearest Station")

with col2:
    st.subheader("2. AI Trip & GPS Fuel Forecast")
    if calculate:
        payload = {
            "distance_km": distance,
            "hour_of_day": hour,
            "is_raining": is_raining,
            "route_corridor": corridor,
            "fuel_liters_left": fuel_left,
            "km_per_liter": 10.0,
            "current_lat": curr_lat,
            "current_lon": curr_lon
        }
        try:
            res = requests.post("http://127.0.0", json=payload, timeout=1.5).json()
            fuel = res["fuel_alert"]
            eta_mins = res["estimated_duration_mins"]
            traffic = res["traffic_condition"]
            total_fare = res["total_fare_ngn"]
            b = res["fare_breakdown"]
        except Exception:
            model = load_local_model()
            features = pd.DataFrame([[distance, hour, is_raining]], columns=["distance_km", "hour_of_day", "is_raining"])
            eta_mins = round(float(model.predict(features)[0]), 1)
            avg_speed = distance / (eta_mins / 60.0)
            traffic = "Heavy Traffic" if avg_speed < 18 else ("Moderate" if avg_speed < 28 else "Clear")
            total_fare, breakdown_obj = calculate_trip_fare(distance, eta_mins, hour, is_raining)
            b = breakdown_obj.model_dump()
            fuel_obj = check_fuel_safety(distance, eta_mins, fuel_left, 10.0, corridor, curr_lat, curr_lon)
            fuel = fuel_obj.model_dump()

        if fuel["is_low_fuel"]:
            st.error(f"🚨 {fuel['alert_message']}")
            safe_voice_text = fuel["alert_message"].replace('"', '')
            components.html(f"""
                <script>
                    const ctx = new (window.AudioContext || window.webkitAudioContext)();
                    const osc = ctx.createOscillator();
                    osc.type = 'triangle';
                    osc.frequency.setValueAtTime(880, ctx.currentTime);
                    osc.connect(ctx.destination);
                    osc.start();
                    osc.stop(ctx.currentTime + 0.4);
                    const msg = new SpeechSynthesisUtterance("{safe_voice_text}");
                    window.speechSynthesis.speak(msg);
                </script>
            """, height=0)
        else:
            st.success(f"✅ {fuel['alert_message']}")

        m1, m2, m3 = st.columns(3)
        m1.metric("Estimated Arrival", f"{eta_mins} mins", traffic)
        m2.metric("Estimated Fare", f"₦{total_fare:,.2f}")
        m3.metric("Nearest Station", f"{fuel['distance_to_station_km']} km")

        st.write("**Itemized Receipt Breakdown**")
        st.write(f"- Base Fare: ₦{b['base_fare_ngn']:,.2f} | Distance: ₦{b['distance_charge_ngn']:,.2f} | Traffic Time: ₦{b['time_charge_ngn']:,.2f} | Surge: {b['surge_multiplier']}x")

        if fuel.get("station_lat") and fuel.get("station_lon"):
            st.write(f"**Nearest Station Location:** {fuel['nearest_station_name']}")
            map_df = pd.DataFrame([
                {"lat": curr_lat, "lon": curr_lon},
                {"lat": fuel["station_lat"], "lon": fuel["station_lon"]}
            ])
            st.map(map_df, zoom=12)
