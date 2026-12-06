from src.fuel_monitor import check_fuel_safety

def test_low_fuel_gps_nearest_station():
    alert = check_fuel_safety(
        distance_km=22.0,
        predicted_mins=45.0,
        fuel_liters_left=2.0,
        km_per_liter=10.0,
        route_corridor="Eleme Junction -> Onne Port",
        current_lat=4.8515,
        current_lon=7.0650
    )
    assert alert.is_low_fuel is True
    assert alert.play_audio_chime is True
    assert "Mobil Filling Station" in alert.nearest_station_name

def test_sufficient_fuel_no_alarm():
    alert = check_fuel_safety(
        distance_km=5.0,
        predicted_mins=12.0,
        fuel_liters_left=15.0,
        km_per_liter=10.0,
        route_corridor="Mile 1 -> GRA Phase 2",
        current_lat=4.8156,
        current_lon=7.0098
    )
    assert alert.is_low_fuel is False
    assert alert.play_audio_chime is False
