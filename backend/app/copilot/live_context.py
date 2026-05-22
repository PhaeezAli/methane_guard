from __future__ import annotations

from .schemas import Citation
from ..models import DashboardResponse


def dashboard_to_context(dashboard: DashboardResponse) -> str:
    alert_lines = []
    for alert in dashboard.alerts:
        alert_lines.append(
            "- "
            f"{alert.title}: severity={alert.severity}, status={alert.status}, "
            f"asset={alert.probable_asset_id}, peak={alert.methane_ppm_peak:.2f} ppm, "
            f"rate={alert.emission_rate_kg_hr:.1f} kg/hr, confidence={alert.confidence:.0%}, "
            f"sensors={', '.join(alert.sensor_ids)}, action={alert.recommended_action}"
        )
    if not alert_lines:
        alert_lines.append("- No active methane alert patterns in the current dashboard window.")

    top_readings = sorted(dashboard.latest_readings, key=lambda item: item.methane_ppm, reverse=True)[:5]
    reading_lines = [
        f"- {reading.sensor_id}: {reading.methane_ppm:.2f} ppm, status={reading.status}, battery={reading.battery_pct:.0f}%"
        for reading in top_readings
    ]

    return "\n".join(
        [
            "Live dashboard context:",
            f"- Active sensors: {dashboard.kpis.active_sensors}",
            f"- Open alerts: {dashboard.kpis.open_alerts}",
            f"- Highest methane: {dashboard.kpis.highest_methane_ppm:.2f} ppm",
            f"- Estimated methane: {dashboard.kpis.estimated_methane_kg_day:.1f} kg/day",
            f"- Daily value at risk: ${dashboard.kpis.avoided_cost_usd_day:,.0f}",
            f"- Mean detection latency: {dashboard.kpis.mean_detection_minutes:.0f} minutes",
            f"- Weather: {dashboard.weather.temperature_c:.1f} C, wind {dashboard.weather.wind_speed_mps:.1f} m/s at {dashboard.weather.wind_direction_deg:.0f} degrees",
            "Alerts:",
            *alert_lines,
            "Top sensor readings:",
            *reading_lines,
            "Emissions report:",
            f"- {dashboard.report.narrative}",
        ]
    )


def live_citation(dashboard: DashboardResponse) -> Citation:
    snippet = (
        f"{dashboard.kpis.open_alerts} open alert(s), peak CH4 "
        f"{dashboard.kpis.highest_methane_ppm:.2f} ppm, "
        f"{dashboard.kpis.estimated_methane_kg_day:.1f} kg/day estimated methane."
    )
    return Citation(
        id="live-dashboard",
        title="Live MethaneGuard dashboard",
        source_type="live",
        source_path="/api/dashboard",
        section_title="Current telemetry snapshot",
        score=1.0,
        snippet=snippet,
    )
