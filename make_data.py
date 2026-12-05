import os
import random
import numpy as np
import pandas as pd

os.makedirs("data", exist_ok=True)
np.random.seed(42)
random.seed(42)

num_trips = 2500
corridors = [
    ("Rumuokoro -> Garrison", 8.5),
    ("Choba -> Eleme Junction", 16.0),
    ("Mile 1 -> GRA Phase 2", 5.5),
    ("Airport Road -> Rumuola", 14.0),
    ("Woji -> Trans-Amadi", 4.5),
    ("Rumuokwuta -> Oil Mill Market", 11.0),
    ("Eleme Junction -> Onne Port", 22.0),
    ("Ada George -> Peter Odili Road", 12.5),
]

rows = []
for _ in range(num_trips):
    route_name, base_dist = random.choice(corridors)
    distance_km = round(base_dist * np.random.uniform(0.85, 1.15), 2)
    hour_of_day = np.random.randint(0, 24)
    is_raining = 1 if np.random.rand() < (0.35 if 12 <= hour_of_day <= 20 else 0.15) else 0

    speed_kmh = np.random.uniform(30, 42)
    if (7 <= hour_of_day <= 9) or (16 <= hour_of_day <= 19):
        speed_kmh *= np.random.uniform(0.45, 0.65)
    if is_raining == 1:
        speed_kmh *= np.random.uniform(0.65, 0.80)

    duration_mins = (distance_km / speed_kmh) * 60 + np.random.normal(0, 2.5)
    duration_mins = round(max(duration_mins, distance_km * 1.2), 1)

    rows.append({
        "route_corridor": route_name,
        "distance_km": distance_km,
        "hour_of_day": hour_of_day,
        "is_raining": is_raining,
        "duration_mins": duration_mins
    })

trips_df = pd.DataFrame(rows)
trips_df.to_csv("data/trips.csv", index=False)
print(f"Created data/trips.csv with {len(trips_df)} realistic trips!")

stations = [
    {"station_id": "PH01", "name": "NNPC Mega Station, Aba Road (Garrison)", "corridor": "Rumuokoro -> Garrison", "km_marker": 6.2, "is_last_stop_before_lonely_stretch": 0, "status": "Active", "station_type": "Petrol/CNG"},
    {"station_id": "PH02", "name": "TotalEnergies, Rumuokoro Roundabout", "corridor": "Choba -> Eleme Junction", "km_marker": 4.0, "is_last_stop_before_lonely_stretch": 0, "status": "Active", "station_type": "Petrol"},
    {"station_id": "PH03", "name": "Mobil Filling Station, Eleme Junction", "corridor": "Eleme Junction -> Onne Port", "km_marker": 1.5, "is_last_stop_before_lonely_stretch": 1, "status": "Active", "station_type": "Petrol/EV"},
    {"station_id": "PH04", "name": "Oando Station, Airport Road (Rukpokwu)", "corridor": "Airport Road -> Rumuola", "km_marker": 3.0, "is_last_stop_before_lonely_stretch": 1, "status": "Active", "station_type": "Petrol"},
    {"station_id": "PH05", "name": "Conoil Station, Peter Odili Road", "corridor": "Ada George -> Peter Odili Road", "km_marker": 9.5, "is_last_stop_before_lonely_stretch": 0, "status": "Active", "station_type": "Petrol/EV"},
    {"station_id": "PH06", "name": "NNPC Retail, East-West Road (Choba)", "corridor": "Choba -> Eleme Junction", "km_marker": 1.0, "is_last_stop_before_lonely_stretch": 1, "status": "Active", "station_type": "Petrol/CNG"},
]

stations_df = pd.DataFrame(stations)
stations_df.to_csv("data/filling_stations.csv", index=False)
print(f"Created data/filling_stations.csv with {len(stations_df)} verified stations!")
