from src.schemas import FareBreakdown

def calculate_trip_fare(
    distance_km: float,
    duration_mins: float,
    hour_of_day: int,
    is_raining: int,
    transport_mode: str = "Shared Bus / Taxi"
):
    is_rush_hour = (7 <= hour_of_day <= 9) or (16 <= hour_of_day <= 19)
    surge = 1.0
    if is_rush_hour:
        surge += 0.10
    if is_raining == 1:
        surge += 0.15

    if transport_mode == "Private Ride-Hailing (Car)":
        # Realistic Port Harcourt Bolt/inDrive economy rates
        base_fare = 300.0
        distance_charge = distance_km * 95.0
        time_charge = duration_mins * 12.0
        subtotal = base_fare + distance_charge + time_charge
        raw_total = max(subtotal * surge, 700.0)
        # Round to nearest ₦50 for realistic cash/transfer pricing
        total_fare = round(raw_total / 50.0) * 50.0
    else:
        # Realistic Port Harcourt Commercial Bus / Shared Taxi rates (₦300 - ₦800 intra-city)
        base_fare = 150.0
        distance_charge = distance_km * 30.0
        time_charge = duration_mins * 3.0
        subtotal = base_fare + distance_charge + time_charge
        raw_total = max(subtotal * surge, 250.0)
        # Round to nearest ₦50 (standard Naira denominations)
        total_fare = round(raw_total / 50.0) * 50.0

    breakdown = FareBreakdown(
        transport_mode=transport_mode,
        base_fare_ngn=base_fare,
        distance_charge_ngn=round(distance_charge, 2),
        time_charge_ngn=round(time_charge, 2),
        surge_multiplier=round(surge, 2)
    )
    return float(total_fare), breakdown
