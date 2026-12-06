import sys
import os
from datetime import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import streamlit.components.v1 as components
import requests
import joblib
import pandas as pd
import pydeck as pdk
from src.pricing import calculate_trip_fare
from src.fuel_monitor import check_fuel_safety

st.set_page_config(page_title="MetroGo AI", layout="wide")
st.title("MetroGo: Port Harcourt AI Transit, Route & Fuel-Safety Co-Pilot")

@st.cache_resource
def load_local_model():
    return joblib.load("src/eta_model.pkl")

@st.cache_data(ttl=3600)
def get_road_route_coords(start_lat, start_lon, end_lat, end_lon):
    """Fetches real road-following coordinates from OSRM so the map draws the actual street route."""
    url = f"http://project-osrm.org{start_lon},{start_lat};{end_lon},{end_lat}?overview=full&geometries=geojson"
    try:
        res = requests.get(url, timeout=4).json()
        if res.get("code") == "Ok":
            # OSRM returns [lon, lat] pairs
            return res["routes"][0]["geometry"]["coordinates"]
    except Exception:
        pass
    # Fallback straight path if routing service is busy
    return [[start_lon, start_lat], [end_lon, end_lat]]

# Real Port Harcourt routes with automatic distances, start GPS & destination GPS
PH_ROUTES = {
    "Rumuokoro -> Garrison": {
        "distance_km": 9.5, "start_lat": 4.8678, "start_lon": 7.0014, "end_lat": 4.8056, "end_lon": 7.0085
    },
    "Rumuokoro -> Choba (UniPort)": {
        "distance_km": 8.0, "start_lat": 4.8678, "start_lon": 7.0014, "end_lat": 4.8942, "end_lon": 6.9125
    },
    "Rumuokoro -> Eleme Junction": {
        "distance_km": 8.5, "start_lat": 4.8678, "start_lon": 7.0014, "end_lat": 4.8515, "end_lon": 7.0650
    },
    "Rumuokoro -> Mile 1 Market": {
        "distance_km": 11.0, "start_lat": 4.8678, "start_lon": 7.0014, "end_lat": 4.7918, "end_lon": 6.9985
    },
    "Eleme Junction -> Onne Port": {
        "distance_km": 22.0, "start_lat": 4.8515, "start_lon": 7.0650, "end_lat": 4.7235, "end_lon": 7.1510
    },
    "Airport Road (Rukpokwu) -> Rumuola": {
        "distance_km": 14.0, "start_lat": 4.9021, "start_lon": 6.9982, "end_lat": 4.8325, "end_lon": 7.0049
    },
    "Ada George -> Peter Odili Road": {
        "distance_km": 12.5, "start_lat": 4.8410, "start_lon": 6.9820, "end_lat": 4.8124, "end_lon": 7.0432
    },
    "Woji -> Trans-Amadi Layout": {
        "distance_km": 4.5, "start_lat": 4.8270, "start_lon": 7.0515, "end_lat": 4.8165, "end_lon": 7.0310
    },
    "Mile 1 -> GRA Phase 2": {
        "distance_km": 5.5, "start_lat": 4.7918, "start_lon": 6.9985, "end_lat": 4.8218, "end_lon": 6.9945
    },
}

col1, col2 = st.columns([1, 1.3])

with col1:
    st.subheader("1. Plan Your Trip")
    corridor = st.selectbox("Choose Route", list(PH_ROUTES.keys()))
    route_info = PH_ROUTES[corridor]
    distance = route_info["distance_km"]
    curr_lat, curr_lon = route_info["start_lat"], route_info["start_lon"]
    dest_lat, dest_lon = route_info["end_lat"], route_info["end_lon"]

    st.info(f"Automatic Route Distance: **{distance} km**")

    # User chooses their own departure time directly
    dep_time = st.time_input("Select Your Departure Time", value=time(8, 0))
    hour = dep_time.hour

    transport_mode = st.radio(
        "Transport Mode",
        ["Shared Bus / Taxi", "Private Ride-Hailing (Car)"],
        horizontal=True
    )

    rain_choice = st.radio("Weather Condition", ["Clear / Dry", "Raining"], horizontal=True)
    is_raining = 1 if rain_choice == "Raining" else 0

    with st.expander("Driver / Rider Fuel-Safety Check (Optional)", expanded=True):
        fuel_left = st.number_input("Fuel Remaining in Tank (Liters)", min_value=0.0, max_value=100.0, value=2.0, step=0.5)

    calculate = st.button("Get Route Directions, ETA & Fair Price", type="primary")

with col2:
    st.subheader("2. Live Route Map, Forecast & Navigation")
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
        m3.metric("Nearest Station", f"{fuel['distance_to_station_km']} km")

        st.write(f"**Receipt ({b['transport_mode']}):** Base ₦{b['base_fare_ngn']:,.0f} + Distance ₦{b['distance_charge_ngn']:,.0f} + Traffic Time ₦{b['time_charge_ngn']:,.0f} (Surge: {b['surge_multiplier']}x)")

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

        # Draw real road route line + Start (Green), Destination (Red), and Filling Station (Yellow) pins
        road_path = get_road_route_coords(curr_lat, curr_lon, dest_lat, dest_lon)
        path_df = pd.DataFrame([{"name": corridor, "path": road_path}])

        markers = [
            {"name": f"START: {corridor.split(' -> ')[0]}", "lat": curr_lat, "lon": curr_lon, "color": [0, 200, 83, 255]},
            {"name": f"DESTINATION: {corridor.split(' -> ')[1]}", "lat": dest_lat, "lon": dest_lon, "color": [255, 61, 0, 255]},
        ]
        if fuel.get("station_lat") and fuel.get("station_lon"):
            markers.append({
                "name": f"FUEL STOP: {fuel['nearest_station_name']}",
                "lat": fuel["station_lat"],
                "lon": fuel["station_lon"],
                "color": [255, 214, 0, 255]
            })
        markers_df = pd.DataFrame(markers)

        view_state = pdk.ViewState(
            latitude=(curr_lat + dest_lat) / 2,
            longitude=(curr_lon + dest_lon) / 2,
            zoom=11.5,
            pitch=0
        )

        route_layer = pdk.Layer(
            "PathLayer",
            data=path_df,
            get_path="path",
            get_width=6,
            width_min_pixels=4,
            get_color=[0, 150, 255, 220],
            pickable=True
        )

        pin_layer = pdk.Layer(
            "ScatterplotLayer",
            data=markers_df,
            get_position=["lon", "lat"],
            get_color="color",
            get_radius=220,
            radius_min_pixels=8,
            pickable=True
        )

        st.pydeck_chart(pdk.Deck(
            layers=[route_layer, pin_layer],
            initial_view_state=view_state,
            tooltip={"text": "{name}"}
        ))
        st.caption("🟢 **Green:** Start Point  |  🔵 **Blue Line:** Driving Route  |  🟡 **Yellow:** Nearest Filling Station  |  🔴 **Red:** Destination")

        # Direct Turn-by-Turn Phone Navigation Link (includes Fuel Station stop automatically if low fuel!)
        if fuel["is_low_fuel"] and fuel.get("station_lat"):
            gmaps_url = f"https://google.com{curr_lat},{curr_lon}&destination={dest_lat},{dest_lon}&waypoints={fuel['station_lat']},{fuel['station_lon']}&travelmode=driving"
            st.link_button("🧭 Open Turn-by-Turn Directions in Google Maps (With Fuel Stop)", gmaps_url)
        else:
            gmaps_url = f"https://google.com{curr_lat},{curr_lon}&destination={dest_lat},{dest_lon}&travelmode=driving"
            st.link_button("🧭 Open Turn-by-Turn Directions in Google Maps", gmaps_url)
