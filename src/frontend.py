# Set-Content -Path src\frontend.py -Value @"
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import streamlit.components.v1 as components
import requests
import joblib
import pandas as pd
import pydeck as pdk
from src.pricing import calculate_trip_fare
from src.fuel_monitor import check_fuel_safety

st.set_page_config(
    page_title="MetroGo | Port Harcourt Transit & Fuel-Safety Telemetry",
    page_icon="🚍",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom Human-Crafted Urban Transit Design System (CSS)
st.markdown("""
<style>
    @import url('https://googleapis.com');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        background-color: #F8FAFC;
        color: #0F172A;
    }

    /* Hide default Streamlit clutter for a true web-app feel */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
        max-width: 1280px;
    }

    /* Top Civic Transit Header */
    .metro-topbar {
        background-color: #0F172A;
        color: #FFFFFF;
        padding: 1.1rem 1.75rem;
        border-radius: 12px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 12px rgba(15, 23, 42, 0.08);
    }
    .metro-brand {
        font-size: 1.35rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .metro-sub {
        font-size: 0.85rem;
        color: #94A3B8;
        font-weight: 400;
    }
    .status-pill {
        background-color: rgba(16, 185, 129, 0.15);
        color: #34D399;
        border: 1px solid rgba(52, 211, 153, 0.3);
        padding: 0.35rem 0.85rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.04em;
    }

    /* Structured Cards */
    .transit-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1.4rem;
        margin-bottom: 1rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .card-label {
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #64748B;
        margin-bottom: 0.35rem;
    }
    .kpi-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.85rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.2;
    }

    /* Traffic Badges */
    .badge-clear { background: #DCFCE7; color: #166534; padding: 3px 10px; border-radius: 6px; font-size: 0.78rem; font-weight: 600; display: inline-block; margin-top: 6px; }
    .badge-moderate { background: #FEF3C7; color: #92400E; padding: 3px 10px; border-radius: 6px; font-size: 0.78rem; font-weight: 600; display: inline-block; margin-top: 6px; }
    .badge-heavy { background: #FEE2E2; color: #991B1B; padding: 3px 10px; border-radius: 6px; font-size: 0.78rem; font-weight: 600; display: inline-block; margin-top: 6px; }

    /* Itemized Receipt Table */
    .receipt-row {
        display: flex;
        justify-content: space-between;
        padding: 0.55rem 0;
        border-bottom: 1px dashed #E2E8F0;
        font-size: 0.92rem;
    }
    .receipt-row:last-child { border-bottom: none; }
    .receipt-mono { font-family: 'JetBrains Mono', monospace; font-weight: 600; }

    /* Primary Action Button */
    div.stButton > button:first-child {
        background-color: #0F172A;
        color: #FFFFFF;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 1.25rem;
        font-weight: 600;
        font-size: 0.95rem;
        width: 100%;
        transition: all 0.2s ease;
    }
    div.stButton > button:first-child:hover {
        background-color: #1E293B;
        box-shadow: 0 4px 10px rgba(15, 23, 42, 0.15);
    }

    /* Navigation Link Button */
    .nav-btn {
        display: inline-block;
        background-color: #059669;
        color: #FFFFFF !important;
        text-decoration: none;
        padding: 0.65rem 1.1rem;
        border-radius: 8px;
        font-weight: 600;
        font-size: 0.88rem;
        margin-top: 0.75rem;
    }
</style>
""", unsafe_allow_html=True)

# Top Navigation Bar
st.markdown("""
<div class="metro-topbar">
    <div>
        <div class="metro-brand">METROGO <span style="color:#38BDF8;">PORT HARCOURT</span></div>
        <div class="metro-sub">Urban Transit Telemetry, Fare Transparency & Fuel-Safety Dispatch</div>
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

left_col, right_col = st.columns([1.05, 1.45], gap="large")

with left_col:
    st.markdown('<div class="card-label">STEP 1 · ROUTE & VEHICLE PARAMETERS</div>', unsafe_allow_html=True)
    transport_mode = st.selectbox("Service Class", ["Shared Bus / Taxi", "Private Ride-Hailing (Car)"])
    current_spot = st.selectbox("Current GPS Origin", list(PH_LANDMARKS.keys()))
    curr_lat, curr_lon = PH_LANDMARKS[current_spot]

    corridor = st.selectbox("Target Corridor", [
        "Rumuokoro -> Garrison",
        "Choba -> Eleme Junction",
        "Mile 1 -> GRA Phase 2",
        "Airport Road -> Rumuola",
        "Woji -> Trans-Amadi",
        "Rumuokwuta -> Oil Mill Market",
        "Eleme Junction -> Onne Port",
        "Ada George -> Peter Odili Road"
    ])

    c_a, c_b = st.columns(2)
    with c_a:
        distance = st.number_input("Distance (km)", min_value=0.5, max_value=150.0, value=14.0, step=0.5)
    with c_b:
        hour = st.number_input("Departure Hour (0–23)", min_value=0, max_value=23, value=17, step=1)

    c_c, c_d = st.columns(2)
    with c_c:
        rain_choice = st.selectbox("Weather Condition", ["Clear / Dry", "Raining"])
        is_raining = 1 if rain_choice == "Raining" else 0
    with c_d:
        fuel_left = st.number_input("Fuel in Tank (Liters)", min_value=0.0, max_value=100.0, value=2.0, step=0.5)

    calculate = st.button("Compute Route Telemetry & Fuel Safety")

with right_col:
    st.markdown('<div class="card-label">STEP 2 · LIVE DISPATCH TELEMETRY & RECEIPT</div>', unsafe_allow_html=True)

    if not calculate:
        st.markdown("""
        <div class="transit-card" style="text-align:center; padding: 3rem 1.5rem; color: #64748B;">
            <div style="font-size: 1.05rem; font-weight: 600; color: #0F172A; margin-bottom: 0.4rem;">Ready for Route Dispatch</div>
            Select your Port Harcourt origin, corridor, and current fuel level on the left to compute arrival times, fair Naira tariffs, and nearest filling stations.
        </div>
        """, unsafe_allow_html=True)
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

        # Fuel Safety Banner + Audio Chime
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

        # 3 Structured KPI Cards
