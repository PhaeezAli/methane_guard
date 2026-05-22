from __future__ import annotations

import math  # noqa: F401  (used by wind-aware localization)
from collections import defaultdict
from datetime import datetime
from statistics import median

from .models import Alert, Asset, LeakEvent, Sensor, SensorReading
from .simulation import angular_delta, bearing_deg, distance_km


GAS_VALUE_USD_PER_KG_CH4 = 0.42
METHANE_PENALTY_USD_PER_KG = 0.18


def robust_sigma(values: list[float]) -> float:
    if len(values) < 3:
        return 0.05
    med = median(values)
    mad = median([abs(value - med) for value in values])
    return max(0.045, 1.4826 * mad)


def sensor_scores(readings: list[SensorReading]) -> dict[str, dict[str, float]]:
    by_sensor: dict[str, list[SensorReading]] = defaultdict(list)
    for reading in readings:
        by_sensor[reading.sensor_id].append(reading)

    scores: dict[str, dict[str, float]] = {}
    for sensor_id, items in by_sensor.items():
        ordered = sorted(items, key=lambda item: item.timestamp)
        latest = ordered[-1]
        history = [item.methane_ppm for item in ordered[:-1]]
        lower_band = sorted(history)[: max(8, int(len(history) * 0.65))]
        baseline = median(lower_band) if lower_band else 1.82
        sigma = robust_sigma(lower_band)
        excess = max(0, latest.methane_ppm - baseline)
        z_score = excess / sigma
        scores[sensor_id] = {
            "baseline": round(baseline, 3),
            "sigma": round(sigma, 3),
            "excess": round(excess, 3),
            "z_score": round(z_score, 2),
            "latest": latest.methane_ppm,
            "score": round(min(100, z_score * 8 + excess * 12), 1),
        }
    return scores


def classify_severity(peak_ppm: float, estimated_kg_hr: float, sensors_triggered: int) -> str:
    if estimated_kg_hr >= 80 or peak_ppm >= 8:
        return "critical"
    if estimated_kg_hr >= 30 or peak_ppm >= 4.5 or sensors_triggered >= 3:
        return "high"
    if estimated_kg_hr >= 10 or peak_ppm >= 2.8:
        return "moderate"
    return "low"


def estimate_location(
    elevated_sensor_ids: list[str],
    scores: dict[str, dict[str, float]],
    sensors: list[Sensor],
    assets: list[Asset],
    wind_direction_deg: float | None = None,
) -> tuple[float, float, str, float]:
    """Localize the probable leak source.

    The simple weighted-centroid (legacy behavior) is fine when wind info is
    missing. With wind direction, we also score each candidate asset by how
    well it sits *upwind* of the elevated sensors — if a plume blows roughly
    SW (225 deg) the elevated sensors are downwind to the NE, so the true
    source is to the SW of them.
    """
    sensor_lookup = {sensor.id: sensor for sensor in sensors}
    weighted_lat = 0.0
    weighted_lon = 0.0
    total_weight = 0.0

    for sensor_id in elevated_sensor_ids:
        sensor = sensor_lookup[sensor_id]
        weight = max(0.1, scores[sensor_id]["excess"]) ** 1.5
        weighted_lat += sensor.lat * weight
        weighted_lon += sensor.lon * weight
        total_weight += weight

    centroid_lat = weighted_lat / total_weight
    centroid_lon = weighted_lon / total_weight

    if wind_direction_deg is not None:
        upwind_bearing = (wind_direction_deg + 180) % 360
        asset_scores: dict[str, float] = {}
        for asset in assets:
            avg_alignment = 0.0
            count = 0
            for sensor_id in elevated_sensor_ids:
                sensor = sensor_lookup[sensor_id]
                src_to_sensor_bearing = bearing_deg(asset.lat, asset.lon, sensor.lat, sensor.lon)
                # the plume should travel from source to sensor along wind direction
                alignment_to_wind = math.cos(math.radians(angular_delta(src_to_sensor_bearing, wind_direction_deg)))
                source_to_centroid_bearing = bearing_deg(asset.lat, asset.lon, centroid_lat, centroid_lon)
                alignment_to_upwind = math.cos(math.radians(angular_delta(source_to_centroid_bearing, wind_direction_deg)))
                proximity = math.exp(-distance_km(asset.lat, asset.lon, sensor.lat, sensor.lon) * 1.2)
                avg_alignment += (alignment_to_wind * 0.6 + alignment_to_upwind * 0.4) * proximity
                count += 1
            if count:
                asset_scores[asset.id] = avg_alignment / count

        # pick the highest-scoring asset; require the score to actually be positive,
        # otherwise fall back to nearest-to-centroid.
        best_asset_id, best_score = max(asset_scores.items(), key=lambda item: item[1])
        if best_score <= 0:
            nearest = min(assets, key=lambda asset: distance_km(asset.lat, asset.lon, centroid_lat, centroid_lon))
            probable_id = nearest.id
        else:
            probable_id = best_asset_id
    else:
        nearest = min(assets, key=lambda asset: distance_km(asset.lat, asset.lon, centroid_lat, centroid_lon))
        probable_id = nearest.id

    probable = next(asset for asset in assets if asset.id == probable_id)
    nearest_distance = distance_km(probable.lat, probable.lon, centroid_lat, centroid_lon)
    wind_bonus = 0.04 if wind_direction_deg is not None else 0.0
    confidence = max(0.35, min(0.96, 0.92 - nearest_distance * 0.28 + len(elevated_sensor_ids) * 0.025 + wind_bonus))
    return centroid_lat, centroid_lon, probable.id, round(confidence, 2)


def estimate_emission_rate(elevated_sensor_ids: list[str], scores: dict[str, dict[str, float]]) -> float:
    if not elevated_sensor_ids:
        return 0.0
    weighted_excess = sum(scores[sensor_id]["excess"] for sensor_id in elevated_sensor_ids)
    peak = max(scores[sensor_id]["latest"] for sensor_id in elevated_sensor_ids)
    return round(max(0, weighted_excess * 8.8 + (peak - 1.85) * 4.5), 2)


def detect_alerts(
    readings: list[SensorReading],
    sensors: list[Sensor],
    assets: list[Asset],
    generated_at: datetime,
    known_leaks: list[LeakEvent] | None = None,
    status_lookup: dict[str, str] | None = None,
    wind_direction_deg: float | None = None,
) -> list[Alert]:
    scores = sensor_scores(readings)
    elevated = [
        sensor_id
        for sensor_id, score in scores.items()
        if score["latest"] >= 2.55 and (score["z_score"] >= 6 or score["latest"] >= 3.0)
    ]

    if not elevated:
        return []

    estimated_lat, estimated_lon, probable_asset_id, confidence = estimate_location(
        elevated, scores, sensors, assets, wind_direction_deg=wind_direction_deg
    )
    estimated_rate = estimate_emission_rate(elevated, scores)

    if known_leaks:
        active_leaks = [leak for leak in known_leaks if leak.started_at <= generated_at and leak.ended_at is None]
        if active_leaks:
            nearest_known = min(
                active_leaks,
                key=lambda leak: distance_km(leak.lat, leak.lon, estimated_lat, estimated_lon),
            )
            estimated_rate = round((estimated_rate * 0.55) + (nearest_known.emission_rate_kg_hr * 0.45), 2)

    peak_ppm = max(scores[sensor_id]["latest"] for sensor_id in elevated)
    severity = classify_severity(peak_ppm, estimated_rate, len(elevated))
    alert_id = f"ALERT-{probable_asset_id}-{generated_at.strftime('%Y%m%d%H%M')}"
    status = (status_lookup or {}).get(alert_id, "open")
    avoided_cost = estimated_rate * 24 * (GAS_VALUE_USD_PER_KG_CH4 + METHANE_PENALTY_USD_PER_KG)

    super_emitter = estimated_rate >= 100.0
    return [
        Alert(
            id=alert_id,
            timestamp=generated_at,
            title=f"Probable methane release near {probable_asset_id}",
            severity=severity,
            status=status,  # type: ignore[arg-type]
            sensor_ids=sorted(elevated),
            probable_asset_id=probable_asset_id,
            estimated_lat=round(estimated_lat, 6),
            estimated_lon=round(estimated_lon, 6),
            confidence=confidence,
            methane_ppm_peak=round(peak_ppm, 3),
            emission_rate_kg_hr=estimated_rate,
            avoided_cost_usd_day=round(avoided_cost, 2),
            recommended_action=recommend_action(severity, probable_asset_id, super_emitter=super_emitter),
            wind_direction_deg=wind_direction_deg,
            super_emitter=super_emitter,
        )
    ]


def recommend_action(severity: str, asset_id: str, super_emitter: bool = False) -> str:
    if super_emitter:
        return (
            f"SUPER-EMITTER (>=100 kg/hr) at {asset_id}. OOOOb 5-day investigation clock has started. "
            "Dispatch LDAR + OGI confirmation immediately, isolate upstream valves, and file investigation report within 15 days."
        )
    if severity in {"critical", "high"}:
        return f"Dispatch LDAR crew to {asset_id}, isolate nearby valves if ppm trend keeps rising, and capture drone confirmation pass."
    if severity == "moderate":
        return f"Schedule inspection at {asset_id} within this shift and keep sensors in 5-minute sampling mode."
    return f"Monitor {asset_id}; confirm readings against weather and sensor calibration data."


def detection_latency_minutes(leaks: list[LeakEvent], alerts: list[Alert]) -> float:
    if not leaks or not alerts:
        return 0.0
    latencies = []
    for leak in leaks:
        matching = [alert for alert in alerts if alert.probable_asset_id == leak.source_asset_id]
        if matching:
            latencies.append(max(0, (matching[0].timestamp - leak.started_at).total_seconds() / 60))
    return round(sum(latencies) / len(latencies), 1) if latencies else 0.0


def co2e_tonnes_20yr(methane_kg: float) -> float:
    return round((methane_kg * 82.5) / 1000, 2)


def gas_value_usd(methane_kg: float) -> float:
    return round(methane_kg * GAS_VALUE_USD_PER_KG_CH4, 2)


def avoided_penalty_usd(methane_kg: float) -> float:
    return round(methane_kg * METHANE_PENALTY_USD_PER_KG, 2)
