import math
from typing import Optional
import pandas as pd
from src.schemas import FuelAlert

def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)

def check_fuel_safety(
    distance_km: float,
    predicted_mins: float,
    fuel_liters_left: Optional[float],
    km_per_liter: float = 10.0,
    route_corridor: str = "Rumuokoro -> Garrison",
    current_lat: float = 4.8678,
    current_lon: float = 7.0014
) -> FuelAlert:
    if fuel_liters_left is None:
        return FuelAlert(
            is_low_fuel=False,
            play_audio_chime=False,
            alert_message="Fuel tracking not provided for this trip."
        )

    base_fuel_needed = distance_km / km_per_liter
    traffic_penalty_liters = (predicted_mins / 60.0) * 0.8
    total_fuel_needed = base_fuel_needed + traffic_penalty_liters
    safety_buffer = 1.5

    stations_df = pd.read_csv("data/filling_stations.csv")
    active = stations_df[stations_df["status"] == "Active"].copy()

    active["dist_km"] = active.apply(
        lambda row: haversine_km(current_lat, current_lon, row["latitude"], row["longitude"]),
        axis=1
    )
    nearest = active.sort_values("dist_km").iloc[0]
    dist_meters = int(nearest["dist_km"] * 1000)

    if fuel_liters_left < (total_fuel_needed + safety_buffer):
        last_stop_note = " (LAST STATION BEFORE LONELY STRETCH!)" if nearest["is_last_stop_before_lonely_stretch"] == 1 else ""
        msg = (
            f"LOW FUEL WARNING: {fuel_liters_left}L left, but traffic on {route_corridor} "
            f"needs ~{total_fuel_needed:.1f}L. Nearest station: {nearest['name']} "
            f"({nearest['dist_km']} km / {dist_meters}m away){last_stop_note}."
        )
        return FuelAlert(
            is_low_fuel=True,
            play_audio_chime=True,
            alert_message=msg,
            nearest_station_name=nearest["name"],
            distance_to_station_km=float(nearest["dist_km"]),
            station_lat=float(nearest["latitude"]),
            station_lon=float(nearest["longitude"])
        )

    return FuelAlert(
        is_low_fuel=False,
        play_audio_chime=False,
        alert_message=f"Fuel OK ({fuel_liters_left}L left; ~{total_fuel_needed:.1f}L needed). Nearest: {nearest['name']} ({nearest['dist_km']} km away).",
        nearest_station_name=nearest["name"],
        distance_to_station_km=float(nearest["dist_km"]),
        station_lat=float(nearest["latitude"]),
        station_lon=float(nearest["longitude"])
    )
