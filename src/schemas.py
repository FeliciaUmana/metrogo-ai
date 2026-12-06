from typing import Optional
from pydantic import BaseModel, Field

class TripRequest(BaseModel):
    distance_km: float = Field(..., gt=0, le=200)
    hour_of_day: int = Field(..., ge=0, le=23)
    is_raining: int = Field(..., ge=0, le=1)
    transport_mode: str = Field(default="Shared Bus / Taxi")
    route_corridor: Optional[str] = "Rumuokoro -> Garrison"
    fuel_liters_left: Optional[float] = Field(default=None, ge=0, le=200)
    km_per_liter: Optional[float] = Field(default=10.0, gt=0, le=50)
    current_lat: Optional[float] = Field(default=4.8678, ge=-90, le=90)
    current_lon: Optional[float] = Field(default=7.0014, ge=-180, le=180)

class FareBreakdown(BaseModel):
    transport_mode: str
    base_fare_ngn: float
    distance_charge_ngn: float
    time_charge_ngn: float
    surge_multiplier: float

class FuelAlert(BaseModel):
    is_low_fuel: bool
    play_audio_chime: bool
    alert_message: str
    nearest_station_name: Optional[str] = None
    distance_to_station_km: Optional[float] = None
    station_lat: Optional[float] = None
    station_lon: Optional[float] = None

class TripResponse(BaseModel):
    estimated_duration_mins: float
    total_fare_ngn: float
    traffic_condition: str
    fare_breakdown: FareBreakdown
    fuel_alert: FuelAlert
