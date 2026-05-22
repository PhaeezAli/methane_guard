from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


Severity = Literal["low", "moderate", "high", "critical"]
AlertStatus = Literal["open", "acknowledged", "resolved"]


class Sensor(BaseModel):
    id: str
    name: str
    sensor_type: Literal["fixed", "drone", "mobile"]
    asset_id: str
    lat: float
    lon: float
    elevation_m: float
    status: Literal["online", "maintenance", "offline"]


class Asset(BaseModel):
    id: str
    name: str
    asset_type: Literal["wellhead", "pipeline", "compressor", "separator", "tank"]
    lat: float
    lon: float
    risk_score: int = Field(ge=0, le=100)
    operator: str


class WeatherSnapshot(BaseModel):
    timestamp: datetime
    wind_speed_mps: float
    wind_direction_deg: float
    temperature_c: float
    humidity_pct: float


class SensorReading(BaseModel):
    timestamp: datetime
    sensor_id: str
    methane_ppm: float
    pressure_kpa: float
    temperature_c: float
    wind_speed_mps: float
    wind_direction_deg: float
    battery_pct: float
    signal_strength: float
    status: Literal["normal", "warning", "alarm"]
    last_seen_minutes: float = 0
    drift_flag: bool = False
    health: Literal["healthy", "degraded", "offline"] = "healthy"


class LeakEvent(BaseModel):
    id: str
    source_asset_id: str
    started_at: datetime
    ended_at: datetime | None = None
    emission_rate_kg_hr: float
    description: str
    lat: float
    lon: float


class Alert(BaseModel):
    id: str
    timestamp: datetime
    title: str
    severity: Severity
    status: AlertStatus
    sensor_ids: list[str]
    probable_asset_id: str
    estimated_lat: float
    estimated_lon: float
    confidence: float = Field(ge=0, le=1)
    methane_ppm_peak: float
    emission_rate_kg_hr: float
    avoided_cost_usd_day: float
    recommended_action: str
    wind_direction_deg: float | None = None
    super_emitter: bool = False


class AlertHistoryRecord(BaseModel):
    id: str
    alert_id: str
    timestamp: datetime
    event: Literal["opened", "acknowledged", "resolved", "reopened", "note"]
    actor: str = "system"
    note: str | None = None
    payload: dict[str, str | float | int | bool | None] = Field(default_factory=dict)


class KpiSummary(BaseModel):
    active_sensors: int
    open_alerts: int
    highest_methane_ppm: float
    estimated_methane_kg_day: float
    avoided_cost_usd_day: float
    mean_detection_minutes: float


class TelemetryPoint(BaseModel):
    timestamp: datetime
    methane_ppm_avg: float
    methane_ppm_max: float
    wind_speed_mps: float
    active_alerts: int


class EmissionsReport(BaseModel):
    window: Literal["daily", "weekly"]
    generated_at: datetime
    period_start: datetime
    period_end: datetime
    detected_events: int
    methane_kg_estimated: float
    co2e_tonnes_20yr: float
    gas_value_usd: float
    avoided_penalty_usd: float
    narrative: str


class SiteResponse(BaseModel):
    assets: list[Asset]
    sensors: list[Sensor]


class DashboardResponse(BaseModel):
    site: SiteResponse
    weather: WeatherSnapshot
    latest_readings: list[SensorReading]
    timeseries: list[TelemetryPoint]
    alerts: list[Alert]
    kpis: KpiSummary
    report: EmissionsReport


class ScenarioRequest(BaseModel):
    source_asset_id: str = "COMP-01"
    emission_rate_kg_hr: float = Field(default=42.0, ge=0, le=250)
    duration_hours: int = Field(default=8, ge=1, le=72)
    wind_shift_deg: float = Field(default=0, ge=-180, le=180)


class ScenarioResponse(BaseModel):
    leak_event: LeakEvent | None
    alerts: list[Alert]
    kpis: KpiSummary


class AlertUpdate(BaseModel):
    status: AlertStatus
