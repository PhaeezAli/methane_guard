from __future__ import annotations

import math
import random
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from .models import Asset, LeakEvent, Sensor, SensorReading, TelemetryPoint, WeatherSnapshot


BASE_LAT = 31.9974
BASE_LON = -102.0779


def utc_now_floor() -> datetime:
    now = datetime.now(timezone.utc)
    return now.replace(minute=(now.minute // 5) * 5, second=0, microsecond=0)


def distance_km(lat_a: float, lon_a: float, lat_b: float, lon_b: float) -> float:
    lat_scale = 111.0
    lon_scale = 111.0 * math.cos(math.radians((lat_a + lat_b) / 2))
    dy = (lat_a - lat_b) * lat_scale
    dx = (lon_a - lon_b) * lon_scale
    return math.sqrt(dx * dx + dy * dy)


def bearing_deg(lat_a: float, lon_a: float, lat_b: float, lon_b: float) -> float:
    lat_scale = 111.0
    lon_scale = 111.0 * math.cos(math.radians((lat_a + lat_b) / 2))
    dx = (lon_b - lon_a) * lon_scale
    dy = (lat_b - lat_a) * lat_scale
    return (math.degrees(math.atan2(dx, dy)) + 360) % 360


def angular_delta(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


class DemoSite:
    """Deterministic synthetic field used by the API and tests."""

    def __init__(self) -> None:
        self.assets = [
            Asset(
                id="WELL-07",
                name="Well Pad 07",
                asset_type="wellhead",
                lat=BASE_LAT + 0.009,
                lon=BASE_LON - 0.019,
                risk_score=71,
                operator="Upstream Ops",
            ),
            Asset(
                id="WELL-12",
                name="Well Pad 12",
                asset_type="wellhead",
                lat=BASE_LAT - 0.011,
                lon=BASE_LON - 0.015,
                risk_score=64,
                operator="Upstream Ops",
            ),
            Asset(
                id="COMP-01",
                name="North Compressor Station",
                asset_type="compressor",
                lat=BASE_LAT + 0.003,
                lon=BASE_LON + 0.004,
                risk_score=89,
                operator="Midstream Ops",
            ),
            Asset(
                id="PIPE-4A",
                name="Pipeline Segment 4A",
                asset_type="pipeline",
                lat=BASE_LAT - 0.004,
                lon=BASE_LON + 0.021,
                risk_score=76,
                operator="Midstream Ops",
            ),
            Asset(
                id="SEP-02",
                name="Central Separator",
                asset_type="separator",
                lat=BASE_LAT + 0.016,
                lon=BASE_LON + 0.014,
                risk_score=57,
                operator="Production Ops",
            ),
            Asset(
                id="TANK-03",
                name="Condensate Tank Battery",
                asset_type="tank",
                lat=BASE_LAT - 0.018,
                lon=BASE_LON + 0.006,
                risk_score=69,
                operator="Production Ops",
            ),
        ]
        self.sensors = [
            Sensor(
                id="S-101",
                name="Pad 07 West Fence",
                sensor_type="fixed",
                asset_id="WELL-07",
                lat=BASE_LAT + 0.010,
                lon=BASE_LON - 0.022,
                elevation_m=874,
                status="online",
            ),
            Sensor(
                id="S-102",
                name="Pad 07 Flowline",
                sensor_type="fixed",
                asset_id="WELL-07",
                lat=BASE_LAT + 0.007,
                lon=BASE_LON - 0.016,
                elevation_m=871,
                status="online",
            ),
            Sensor(
                id="S-201",
                name="Pad 12 Manifold",
                sensor_type="fixed",
                asset_id="WELL-12",
                lat=BASE_LAT - 0.012,
                lon=BASE_LON - 0.018,
                elevation_m=868,
                status="online",
            ),
            Sensor(
                id="S-202",
                name="Pad 12 South Road",
                sensor_type="fixed",
                asset_id="WELL-12",
                lat=BASE_LAT - 0.015,
                lon=BASE_LON - 0.012,
                elevation_m=868,
                status="online",
            ),
            Sensor(
                id="S-301",
                name="Compressor North",
                sensor_type="fixed",
                asset_id="COMP-01",
                lat=BASE_LAT + 0.006,
                lon=BASE_LON + 0.003,
                elevation_m=879,
                status="online",
            ),
            Sensor(
                id="S-302",
                name="Compressor South",
                sensor_type="fixed",
                asset_id="COMP-01",
                lat=BASE_LAT,
                lon=BASE_LON + 0.007,
                elevation_m=877,
                status="online",
            ),
            Sensor(
                id="S-401",
                name="Pipeline Mile 18",
                sensor_type="fixed",
                asset_id="PIPE-4A",
                lat=BASE_LAT - 0.002,
                lon=BASE_LON + 0.018,
                elevation_m=872,
                status="online",
            ),
            Sensor(
                id="S-402",
                name="Pipeline Creek Crossing",
                sensor_type="fixed",
                asset_id="PIPE-4A",
                lat=BASE_LAT - 0.008,
                lon=BASE_LON + 0.024,
                elevation_m=864,
                status="online",
            ),
            Sensor(
                id="S-501",
                name="Separator East",
                sensor_type="fixed",
                asset_id="SEP-02",
                lat=BASE_LAT + 0.017,
                lon=BASE_LON + 0.017,
                elevation_m=882,
                status="online",
            ),
            Sensor(
                id="D-901",
                name="Autonomous Drone Transect",
                sensor_type="drone",
                asset_id="COMP-01",
                lat=BASE_LAT + 0.002,
                lon=BASE_LON + 0.012,
                elevation_m=910,
                status="online",
            ),
        ]
        self.alert_status: dict[str, str] = {}

    def asset_by_id(self, asset_id: str) -> Asset:
        return next(asset for asset in self.assets if asset.id == asset_id)

    def default_leak(self, now: datetime) -> LeakEvent:
        source = self.asset_by_id("COMP-01")
        return LeakEvent(
            id="LEAK-2026-001",
            source_asset_id=source.id,
            started_at=now - timedelta(hours=7, minutes=30),
            ended_at=None,
            emission_rate_kg_hr=42.0,
            description="Simulated packing-seal leak at compressor station discharge header.",
            lat=source.lat + 0.0012,
            lon=source.lon - 0.0009,
        )

    def scenario_leak(
        self,
        source_asset_id: str,
        emission_rate_kg_hr: float,
        duration_hours: int,
        now: datetime,
    ) -> LeakEvent | None:
        if emission_rate_kg_hr <= 0:
            return None
        source = self.asset_by_id(source_asset_id)
        return LeakEvent(
            id=f"SCENARIO-{source.id}",
            source_asset_id=source.id,
            started_at=now - timedelta(hours=duration_hours),
            ended_at=None,
            emission_rate_kg_hr=emission_rate_kg_hr,
            description=f"Injected demo leak at {source.name}.",
            lat=source.lat,
            lon=source.lon,
        )

    def weather_at(self, timestamp: datetime, wind_shift_deg: float = 0) -> WeatherSnapshot:
        seed = int(timestamp.timestamp() // 1800)
        rng = random.Random(seed)
        day_fraction = (timestamp.hour * 60 + timestamp.minute) / 1440
        wind_direction = (222 + 28 * math.sin(day_fraction * math.tau) + wind_shift_deg) % 360
        return WeatherSnapshot(
            timestamp=timestamp,
            wind_speed_mps=round(3.2 + 1.1 * math.sin(day_fraction * math.tau + 1.2) + rng.uniform(-0.3, 0.3), 2),
            wind_direction_deg=round(wind_direction, 1),
            temperature_c=round(27 + 7 * math.sin(day_fraction * math.tau - 1.1) + rng.uniform(-0.5, 0.5), 1),
            humidity_pct=round(41 + 11 * math.cos(day_fraction * math.tau) + rng.uniform(-2.0, 2.0), 1),
        )

    def generate_readings(
        self,
        hours: int,
        interval_minutes: int = 15,
        leaks: list[LeakEvent] | None = None,
        wind_shift_deg: float = 0,
        now: datetime | None = None,
    ) -> list[SensorReading]:
        current = now or utc_now_floor()
        start = current - timedelta(hours=hours)
        leaks = leaks or []
        readings: list[SensorReading] = []
        steps = int(hours * 60 / interval_minutes) + 1

        for step in range(steps):
            ts = start + timedelta(minutes=step * interval_minutes)
            weather = self.weather_at(ts, wind_shift_deg=wind_shift_deg)
            for sensor in self.sensors:
                rng = random.Random(f"{sensor.id}-{int(ts.timestamp() // 60)}")
                baseline = 1.82 + rng.uniform(-0.035, 0.035)
                methane = baseline + self._daily_drift(ts, sensor.id)

                for leak in leaks:
                    if leak.started_at <= ts and (leak.ended_at is None or ts <= leak.ended_at):
                        methane += self._plume_concentration(sensor, leak, weather)

                methane = max(1.72, methane)
                pressure = 812 + rng.uniform(-7, 7) + (8 if sensor.asset_id.startswith("COMP") else 0)
                battery = 95 - (step / max(steps, 1)) * 2.5 - rng.uniform(0, 1.2)
                status = "normal"
                if methane >= 4.5:
                    status = "alarm"
                elif methane >= 2.55:
                    status = "warning"

                last_seen, drift_flag, health = self._sensor_health(sensor.id, ts, step, steps, battery)
                readings.append(
                    SensorReading(
                        timestamp=ts,
                        sensor_id=sensor.id,
                        methane_ppm=round(methane, 3),
                        pressure_kpa=round(pressure, 2),
                        temperature_c=weather.temperature_c,
                        wind_speed_mps=weather.wind_speed_mps,
                        wind_direction_deg=weather.wind_direction_deg,
                        battery_pct=round(max(62, battery), 1),
                        signal_strength=round(rng.uniform(82, 99), 1),
                        status=status,
                        last_seen_minutes=round(last_seen, 1),
                        drift_flag=drift_flag,
                        health=health,
                    )
                )
        return readings

    def timeseries(self, readings: list[SensorReading], interval_minutes: int = 15) -> list[TelemetryPoint]:
        grouped: dict[datetime, list[SensorReading]] = defaultdict(list)
        for reading in readings:
            grouped[reading.timestamp].append(reading)

        points: list[TelemetryPoint] = []
        for timestamp in sorted(grouped):
            bucket = grouped[timestamp]
            points.append(
                TelemetryPoint(
                    timestamp=timestamp,
                    methane_ppm_avg=round(sum(r.methane_ppm for r in bucket) / len(bucket), 3),
                    methane_ppm_max=round(max(r.methane_ppm for r in bucket), 3),
                    wind_speed_mps=round(sum(r.wind_speed_mps for r in bucket) / len(bucket), 2),
                    active_alerts=sum(1 for r in bucket if r.status == "alarm"),
                )
            )
        return points

    def latest_readings(self, readings: list[SensorReading]) -> list[SensorReading]:
        latest: dict[str, SensorReading] = {}
        for reading in readings:
            latest[reading.sensor_id] = reading
        return sorted(latest.values(), key=lambda item: item.sensor_id)

    def update_alert_status(self, alert_id: str, status: str) -> None:
        self.alert_status[alert_id] = status

    def status_for_alert(self, alert_id: str) -> str:
        return self.alert_status.get(alert_id, "open")

    def _daily_drift(self, timestamp: datetime, sensor_id: str) -> float:
        phase = (sum(ord(c) for c in sensor_id) % 12) / 12
        day_fraction = (timestamp.hour * 60 + timestamp.minute) / 1440
        return 0.035 * math.sin((day_fraction + phase) * math.tau)

    def _sensor_health(
        self,
        sensor_id: str,
        ts: datetime,
        step: int,
        steps: int,
        battery: float,
    ) -> tuple[float, bool, str]:
        """Lightweight synthetic health signals for the dashboard overlay."""
        # Two intentionally degraded sensors for visual variety.
        degraded = {"S-202", "S-402"}
        intermittent = sensor_id in degraded
        seed = int(ts.timestamp() // 600) ^ hash(sensor_id)
        rng = random.Random(seed)
        if intermittent and rng.random() < 0.18:
            last_seen = rng.uniform(8, 28)
        else:
            last_seen = rng.uniform(0.5, 4.5)

        drift_flag = sensor_id in {"S-301", "S-202"} and rng.random() < 0.22
        if battery <= 70 or last_seen > 12 or drift_flag:
            health: str = "degraded"
        elif last_seen > 25:
            health = "offline"
        else:
            health = "healthy"
        return last_seen, drift_flag, health

    def _plume_concentration(self, sensor: Sensor, leak: LeakEvent, weather: WeatherSnapshot) -> float:
        dist = max(0.05, distance_km(sensor.lat, sensor.lon, leak.lat, leak.lon))
        plume_bearing = bearing_deg(leak.lat, leak.lon, sensor.lat, sensor.lon)
        downwind_alignment = max(0.0, math.cos(math.radians(angular_delta(weather.wind_direction_deg, plume_bearing))))
        alignment = 0.24 + 0.76 * downwind_alignment
        spread = math.exp(-dist * 2.45)
        wind_dilution = 1 / max(0.85, weather.wind_speed_mps * 0.5)
        source_bonus = 1.18 if sensor.asset_id == leak.source_asset_id else 1.0
        return leak.emission_rate_kg_hr * 0.24 * spread * alignment * wind_dilution * source_bonus
