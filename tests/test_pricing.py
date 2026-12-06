from src.pricing import calculate_trip_fare

def test_shared_bus_realistic_fare():
    total, breakdown = calculate_trip_fare(distance_km=9.5, duration_mins=20.0, hour_of_day=12, is_raining=0, transport_mode="Shared Bus / Taxi")
    assert breakdown.surge_multiplier == 1.0
    assert total == 500.0  # Realistic Port Harcourt bus/taxi fare

def test_private_ride_hailing_rain_rush_hour():
    total, breakdown = calculate_trip_fare(distance_km=9.5, duration_mins=30.0, hour_of_day=17, is_raining=1, transport_mode="Private Ride-Hailing (Car)")
    assert breakdown.surge_multiplier == 1.25
    assert total == 1950.0  # Realistic Port Harcourt Bolt/inDrive fare
