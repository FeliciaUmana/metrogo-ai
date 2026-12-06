import sys
import os
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import streamlit.components.v1 as components
import requests
import joblib
import pandas as pd
from src.pricing import calculate_trip_fare
from src.fuel_monitor import check_fuel_safety

st.set_page_config(page_title="MetroGo AI", layout="wide")
st.title("MetroGo: Port Harcourt AI Transit, Fare & Fuel-Safety Co-Pilot")

@st.cache_resource
def load_local_model():
    return joblib.load("src/eta_model.pkl")

# Real Port Harcourt routes with automatic distances & starting GPS coordinates
PH_ROUTES = {
    "Rumuokoro -> Garrison": {"distance_km": 9.5, "start_lat": 4.8678, "start_lon": 7.0014},
    "Rumuokoro -> Choba (UniPort)": {"distance_km": 8.0, "start_lat": 4.8678, "start_lon": 7.0014},
    "Rumuokoro -> Eleme Junction": {"distance_km": 8.5, "start_lat": 4.8678, "start_lon": 7.0014},
    "Rumuokoro -> Mile 1 Market": {"distance_km": 11.0, "start_lat": 4.8678, "start_lon": 7.0014},
    "Eleme Junction -> Onne Port": {"distance_km": 22.0, "start_lat": 4.8515, "start_lon": 7.0650},
    "Airport Road (Rukpokwu) -> Rumuola": {"distance_km": 14.0, "start_lat": 4.9021, "start_lon": 6.9982},
    "Ada George -> Peter Odili Road": {"distance_km": 12.5, "start_lat": 4.8410, "start_lon": 6.9820},
    "Woji -> Trans-Amadi Layout": {"distance_km": 4.5, "start_lat": 4.8270, "start_lon": 7.0515},
    "Mile 1 -> GRA Phase 2": {"distance_km": 5.5, "start_lat": 4.8045, "start_lon": 6.9912},
}

# Detect current real-world hour in Port Harcourt (WAT / Africa/Lagos)
now_wat = datetime.now(ZoneInfo("Africa/Lagos"))

col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Select Your Route & Ride Type")
    corridor = st.selectbox("Choose Route", list(PH_ROUTES.keys()))
    route_info = PH_ROUTES[corridor]
    distance = route_info["distance_km"]
    curr_lat = route_info["start_lat"]
    curr_lon = route_info["start_lon"]

    st.info(f"Automatic Route Distance: **{distance} km** | Live Port Harcourt Time: **{now_wat.strftime('%I:%M %p')}**")

    transport_mode = st.radio(
        "Transport Mode",
        ["Shared Bus / Taxi", "Private Ride-Hailing (Car)"],
        horizontal=True
    )

    plan_ahead = st.checkbox("Plan for a different time of day?")
    if plan_ahead:
        hour = st.slider("Select Departure Hour (0 - 23)", 0, 23, now_wat.hour)
    else:
        hour = now_wat.hour

    rain_choice = st.radio("Current Weather", ["Clear / Dry", "Raining"], horizontal=True)
    is_raining = 1 if rain_choice == "Raining" else 0

    with st.expander("Driver / Rider Fuel-Safety Check (Optional)"):
        fuel_left = st.number_input("Fuel Remaining in Tank (Liters)", min_value=0.0, max_value=100.0, value=2.0, step=0.5)

    calculate = st.button("Check Travel Time, Fair Price & Fuel Safety", type="primary")

with col2:
    st.subheader("2. Live Trip Forecast & Fair Price")
    if calculate:
        payload = {
            "distance_km": distance,
            "hour_of_day": hour,
            "is_raining": is_raining,
            "transport_mode": transport_mode,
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
            total_fare, breakdown_obj = calculate_trip_fare(distance, eta_mins, hour, is_raining, transport_mode)
            b = breakdown_obj.model_dump()
            fuel_obj = check_fuel_safety(distance, eta_mins, fuel_left, 10.0, corridor, curr_lat, curr_lon)
            fuel = fuel_obj.model_dump()

        m1, m2, m3 = st.columns(3)
        m1.metric("Estimated Arrival", f"{eta_mins} mins", traffic)
        m2.metric("Fair Price Estimate", f"₦{total_fare:,.0f}")
        m3.metric("Nearest Fuel Station", f"{fuel['distance_to_station_km']} km")

        st.write("**Transparent Fare Receipt**")
        st.write(f"- Mode: **{b['transport_mode']}** | Base: ₦{b['base_fare_ngn']:,.0f} | Distance ({distance} km): ₦{b['distance_charge_ngn']:,.0f} | Traffic Time: ₦{b['time_charge_ngn']:,.0f} | Surge: {b['surge_multiplier']}x")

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

        if fuel.get("station_lat") and fuel.get("station_lon"):
            st.write(f"**Nearest Verified Station:** {fuel['nearest_station_name']}")
            map_df = pd.DataFrame([
                {"lat": curr_lat, "lon": curr_lon},
                {"lat": fuel["station_lat"], "lon": fuel["station_lon"]}
            ])
            st.map(map_df, zoom=12)
