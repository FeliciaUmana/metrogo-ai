from typing import Optional
import pandas as pd
from src.schemas import FuelAlert

def check_fuel_safety(
    distance_km: float,
    predicted_mins: float,
    fuel_liters_left: Optional[float],
    km_per_liter: float = 10.0,
    route_corridor: str = "Rumuokoro -> Garrison"
) -> FuelAlert:
    if fuel_liters_left is None:
        return FuelAlert(
            is_low_fuel=False,
            play_audio_chime=False,
            alert_message="Fuel tracking not provided for this trip."
        )

    # Traffic idling burns extra fuel (~0.015 liters per extra traffic minute)
    base_fuel_needed = distance_km / km_per_liter
    traffic_penalty_liters = (predicted_mins / 60.0) * 0.8
    total_fuel_needed = base_fuel_needed + traffic_penalty_liters
    safety_buffer = 1.5  # Keep at least 1.5L reserve so rider is never stranded

    stations_df = pd.read_csv("data/filling_stations.csv")
    corridor_stations = stations_df[
        (stations_df["corridor"] == route_corridor) & (stations_df["status"] == "Active")
    ]
    if corridor_stations.empty:
        corridor_stations = stations_df[stations_df["status"] == "Active"]

    nearest = corridor_stations.iloc[0]

    if fuel_liters_left < (total_fuel_needed + safety_buffer):
        last_stop_note = " (LAST STATION BEFORE LONELY STRETCH!)" if nearest["is_last_stop_before_lonely_stretch"] == 1 else ""
        msg = (
            f"LOW FUEL WARNING: You have {fuel_liters_left}L left, but traffic on {route_corridor} "
            f"needs ~{total_fuel_needed:.1f}L. Stop at {nearest['name']} ({nearest['km_marker']} km ahead){last_stop_note}."
        )
        return FuelAlert(
            is_low_fuel=True,
            play_audio_chime=True,
            alert_message=msg,
            nearest_station_name=nearest["name"],
            distance_to_station_km=float(nearest["km_marker"])
        )

    return FuelAlert(
        is_low_fuel=False,
        play_audio_chime=False,
        alert_message=f"Fuel OK ({fuel_liters_left}L available; ~{total_fuel_needed:.1f}L needed for trip).",
        nearest_station_name=nearest["name"],
        distance_to_station_km=float(nearest["km_marker"])
    )
