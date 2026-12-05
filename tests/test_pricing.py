from src.pricing import calculate_trip_fare

def test_no_surge_pricing():
    total, breakdown = calculate_trip_fare(distance_km=5.0, duration_mins=10.0, hour_of_day=12, is_raining=0)
    assert breakdown.surge_multiplier == 1.0
    assert total == 1800.0

def test_rush_hour_and_rain_surge():
    total, breakdown = calculate_trip_fare(distance_km=5.0, duration_mins=10.0, hour_of_day=17, is_raining=1)
    assert breakdown.surge_multiplier == 1.5
    assert total == 2700.0
