from src.schemas import FareBreakdown

def calculate_trip_fare(
    distance_km: float,
    duration_mins: float,
    hour_of_day: int,
    is_raining: int,
    transport_mode: str = "Shared Bus / Taxi"
):
    if transport_mode == "Private Ride-Hailing (Car)":
        base_fare = 500.0
        distance_charge = distance_km * 200.0
        time_charge = duration_mins * 30.0
    else:
        # Realistic Shared Bus / Drop-Taxi Port Harcourt pricing
        base_fare = 150.0
        distance_charge = distance_km * 35.0
        time_charge = duration_mins * 5.0

    is_rush_hour = (7 <= hour_of_day <= 9) or (16 <= hour_of_day <= 19)
    surge = 1.0
    if is_rush_hour:
        surge += 0.2
    if is_raining == 1:
        surge += 0.3

    subtotal = base_fare + distance_charge + time_charge
    total_fare = round(subtotal * surge, 2)

    breakdown = FareBreakdown(
        base_fare_ngn=base_fare,
        distance_charge_ngn=round(distance_charge, 2),
        time_charge_ngn=round(time_charge, 2),
        surge_multiplier=round(surge, 2)
    )
    return total_fare, breakdown
