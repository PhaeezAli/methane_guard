from __future__ import annotations

import csv
from datetime import datetime, timedelta
from io import StringIO
from typing import Literal

from .analytics import avoided_penalty_usd, co2e_tonnes_20yr, gas_value_usd
from .models import Alert, EmissionsReport


def build_emissions_report(
    alerts: list[Alert],
    generated_at: datetime,
    window: Literal["daily", "weekly"] = "daily",
) -> EmissionsReport:
    hours = 24 if window == "daily" else 24 * 7
    period_start = generated_at - timedelta(hours=hours)
    active_alerts = [alert for alert in alerts if alert.timestamp >= period_start]
    methane_kg = round(sum(alert.emission_rate_kg_hr for alert in active_alerts) * min(hours, 24), 2)
    event_count = len(active_alerts)
    narrative = (
        f"{event_count} methane event(s) detected. Estimated abatement opportunity is "
        f"{methane_kg:,.1f} kg CH4, equivalent to {co2e_tonnes_20yr(methane_kg):,.1f} tCO2e "
        "on a 20-year methane basis."
    )
    if not active_alerts:
        narrative = "No active methane leak patterns detected in the selected reporting window."

    return EmissionsReport(
        window=window,
        generated_at=generated_at,
        period_start=period_start,
        period_end=generated_at,
        detected_events=event_count,
        methane_kg_estimated=methane_kg,
        co2e_tonnes_20yr=co2e_tonnes_20yr(methane_kg),
        gas_value_usd=gas_value_usd(methane_kg),
        avoided_penalty_usd=avoided_penalty_usd(methane_kg),
        narrative=narrative,
    )


def report_to_csv(report: EmissionsReport, alerts: list[Alert]) -> str:
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["metric", "value"])
    writer.writerow(["window", report.window])
    writer.writerow(["period_start", report.period_start.isoformat()])
    writer.writerow(["period_end", report.period_end.isoformat()])
    writer.writerow(["detected_events", report.detected_events])
    writer.writerow(["methane_kg_estimated", report.methane_kg_estimated])
    writer.writerow(["co2e_tonnes_20yr", report.co2e_tonnes_20yr])
    writer.writerow(["gas_value_usd", report.gas_value_usd])
    writer.writerow(["avoided_penalty_usd", report.avoided_penalty_usd])
    writer.writerow([])
    writer.writerow(["alert_id", "severity", "status", "probable_asset", "emission_rate_kg_hr", "confidence"])
    for alert in alerts:
        writer.writerow(
            [
                alert.id,
                alert.severity,
                alert.status,
                alert.probable_asset_id,
                alert.emission_rate_kg_hr,
                alert.confidence,
            ]
        )
    return output.getvalue()
