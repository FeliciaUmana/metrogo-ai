#Set-Content -Path src\frontend.py -Value @'
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import streamlit.components.v1 as components
import requests
import joblib
import pandas as pd
from src.pricing import calculate_trip_fare
from src.fuel_monitor import check_fuel_safety, haversine_km

st.set_page_config(
    page_title="MetroGo | Port Harcourt Transit & Fuel-Safety Telemetry",
    page_icon="🚍",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    @import url('https://googleapis.com');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
        max-width: 1280px;
    }
    .metro-topbar {
        background-color: #0F172A;
        color: #FFFFFF;
        padding: 1.1rem 1.75rem;
        border-radius: 12px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 1.5rem;
    }
    .metro-brand {
        font-size: 1.35rem;
        font-weight: 700;
        letter-spacing: -0.02em;
    }
    .metro-sub {
        font-size: 0.85rem;
        color: #94A3B8;
    }
    .status-pill {
        background-color: rgba(16, 185, 129, 0.15);
        color: #34D399;
        border: 1px solid rgba(52, 211, 153, 0.3);
        padding: 0.35rem 0.85rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    div.stButton > button:first-child {
        background-color: #0F172A;
        color: #FFFFFF;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 1.25rem;
        font-weight: 600;
        font-size: 0.95rem;
        width: 100%;
    }
    div.stButton > button:first-child:hover {
        background-color: #1E293B;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="metro-topbar">
    <div>
        <div class="metro-brand">METROGO <span style="color:#38BDF8;">PORT HARCOURT</span></div>
        <div class="metro-sub">Urban Transit Telemetry, Fare Transparency & GPS Fuel-Safety Dispatch</div>
    </div>
    <div class="status-pill">● SYSTEM ONLINE</div>
</div>
""", unsafe_allow_html=True)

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
    "Trans-Amadi Industrial Layout": (4.8165, 7.0310),
    "GRA Phase 2 (Tombia Street)": (4.8218, 6.9945),
}

CORRIDOR_DISTANCES = {
    "Rumuokoro -> Garrison": 8.5,
    "Choba -> Eleme Junction": 16.0,
    "Mile 1 -> GRA Phase 2": 5.5,
    "Airport Road -> Rumuola": 14.0,
    "Woji -> Trans-Amadi": 4.5,
    "Rumuokwuta -> Oil Mill Market": 11.0,
    "Eleme Junction -> Onne Port": 22.0,
    "Ada George -> Peter Odili Road": 12.5,
}

left_col, right_col = st.columns([1.05, 1.45], gap="large")

with left_col:
    st.caption("STEP 1 · ROUTE & VEHICLE PARAMETERS")
    transport_mode = st.selectbox("Service Class", ["Shared Bus / Taxi", "Private Ride-Hailing (Car)"])
    current_spot = st.selectbox("Current GPS Origin", list(PH_LANDMARKS.keys()))
    curr_lat, curr_lon = PH_LANDMARKS[current_spot]

    corridor = st.selectbox("Target Corridor", list(CORRIDOR_DISTANCES.keys()))
    auto_dist = CORRIDOR_DISTANCES[corridor]
    st.info(f"📍 Automatic Corridor Distance: **{auto_dist} km** (adjust below if taking a detour)")

    c_a, c_b = st.columns(2)
    with c_a:
        distance = st.number_input("Distance (km)", min_value=0.5, max_value=150.0, value=float(auto_dist), step=0.5)
    with c_b:
        hour = st.number_input("Departure Hour (0–23)", min_value=0, max_value=23, value=17, step=1)

    c_c, c_d = st.columns(2)
    with c_c:
        rain_choice = st.selectbox("Weather Condition", ["Clear / Dry", "Raining"])
        is_raining = 1 if rain_choice == "Raining" else 0
    with c_d:
        fuel_left = st.number_input("Fuel in Tank (Liters)", min_value=0.0, max_value=100.0, value=2.0, step=0.5)

    calculate = st.button("Compute Route Telemetry, Receipt & Nearby Stations")

with right_col:
    st.caption("STEP 2 · LIVE DISPATCH TELEMETRY & RECEIPT")

    if not calculate:
        with st.container(border=True):
            st.subheader("Ready for Route Dispatch")
            st.write("Select your Port Harcourt origin, corridor, and fuel level on the left to compute arrival times, itemized Naira receipts, GPS route map, and nearby filling stations.")
    else:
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

        # 1. Fuel Safety Banner + Audio Chime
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

        # 2. Key Metrics Row
        k1, k2, k3 = st.columns(3)
        with k1:
            with st.container(border=True):
                st.metric("Estimated Arrival", f"{eta_mins} mins", traffic)
        with k2:
            with st.container(border=True):
                st.metric("Estimated Tariff", f"₦{total_fare:,.2f}", transport_mode)
        with k3:
            with st.container(border=True):
                st.metric("Nearest Station", f"{fuel['distance_to_station_km']} km", f"{int(fuel['distance_to_station_km']*1000)}m away")

        # 3. Transparent Fare Receipt Breakdown
        with st.container(border=True):
            st.subheader("Transparent Fare Receipt Breakdown")
            receipt_data = pd.DataFrame([
                {"Charge Item": "Base Flag-Down Tariff", "Amount": f"₦{b['base_fare_ngn']:,.2f}"},
                {"Charge Item": f"Distance Charge ({distance} km)", "Amount": f"₦{b['distance_charge_ngn']:,.2f}"},
                {"Charge Item": f"Traffic Duration Charge ({eta_mins} mins)", "Amount": f"₦{b['time_charge_ngn']:,.2f}"},
                {"Charge Item": "Rush-Hour / Rain Surge Multiplier", "Amount": f"{b['surge_multiplier']}x"},
                {"Charge Item": "TOTAL CALCULATED FARE", "Amount": f"₦{total_fare:,.2f}"},
            ])
            st.dataframe(receipt_data, use_container_width=True, hide_index=True)

        # 4. Interactive GPS Map + Top 5 Nearest Filling Stations
        stations_df = pd.read_csv("data/filling_stations.csv")
        active_stations = stations_df[stations_df["status"] == "Active"].copy()
        active_stations["Distance (km)"] = active_stations.apply(
            lambda r: haversine_km(curr_lat, curr_lon, r["latitude"], r["longitude"]), axis=1
        )
        nearby_top5 = active_stations.sort_values("Distance (km)").head(5).copy()
        nearby_top5["Meters Away"] = (nearby_top5["Distance (km)"] * 1000).astype(int)

        st.subheader("Live GPS Map · Origin vs. Nearby Stations")
        st.caption("🔵 Blue = Your Current Location | 🔴 Red = Nearest Station | 🟢 Green = Other Nearby Stations")
        pin_rows = [{"lat": curr_lat, "lon": curr_lon, "color": "#2563EB", "size": 180}]
        for _, row in nearby_top5.iterrows():
            pin_color = "#DC2626" if row["name"] == fuel["nearest_station_name"] else "#059669"
            pin_rows.append({
                "lat": float(row["latitude"]),
                "lon": float(row["longitude"]),
                "color": pin_color,
                "size": 150
            })

        pins_df = pd.DataFrame(pin_rows)
