from __future__ import annotations

import asyncio
import json
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse

from .alert_store import AlertHistoryStore
from .analytics import detect_alerts, detection_latency_minutes
from .copilot.schemas import ChatRequest, ChatResponse, SourceSummary
from .copilot.service import CopilotService, get_default_knowledge_base
from .models import (
    AlertHistoryRecord,
    AlertUpdate,
    DashboardResponse,
    KpiSummary,
    ScenarioRequest,
    ScenarioResponse,
    SiteResponse,
)
from .reporting import build_emissions_report, report_to_csv
from .simulation import DemoSite, utc_now_floor


app = FastAPI(
    title="MethaneGuard AI API",
    description="Synthetic methane leak detection, localization, and emissions intelligence API.",
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

site = DemoSite()
alert_history = AlertHistoryStore()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "methaneguard-ai"}


@app.get("/api/site", response_model=SiteResponse)
def get_site() -> SiteResponse:
    return SiteResponse(assets=site.assets, sensors=site.sensors)


@app.get("/api/dashboard", response_model=DashboardResponse)
def get_dashboard(hours: int = 24) -> DashboardResponse:
    now = utc_now_floor()
    leak = site.default_leak(now)
    readings = site.generate_readings(hours=max(4, min(hours, 72)), leaks=[leak], now=now)
    latest = site.latest_readings(readings)
    weather = site.weather_at(now)
    alerts = detect_alerts(
        readings,
        site.sensors,
        site.assets,
        generated_at=now,
        known_leaks=[leak],
        status_lookup=site.alert_status,
        wind_direction_deg=weather.wind_direction_deg,
    )
    report = build_emissions_report(alerts, generated_at=now, window="daily")
    return DashboardResponse(
        site=SiteResponse(assets=site.assets, sensors=site.sensors),
        weather=weather,
        latest_readings=latest,
        timeseries=site.timeseries(readings),
        alerts=alerts,
        kpis=build_kpis(latest, alerts, [leak]),
        report=report,
    )


@app.get("/api/telemetry")
def get_telemetry(hours: int = 24) -> dict[str, object]:
    now = utc_now_floor()
    leak = site.default_leak(now)
    readings = site.generate_readings(hours=max(1, min(hours, 72)), leaks=[leak], now=now)
    return {
        "readings": readings,
        "timeseries": site.timeseries(readings),
    }


@app.post("/api/scenarios", response_model=ScenarioResponse)
def run_scenario(payload: ScenarioRequest) -> ScenarioResponse:
    try:
        now = utc_now_floor()
        leak = site.scenario_leak(
            source_asset_id=payload.source_asset_id,
            emission_rate_kg_hr=payload.emission_rate_kg_hr,
            duration_hours=payload.duration_hours,
            now=now,
        )
    except StopIteration as exc:
        raise HTTPException(status_code=404, detail="Unknown source_asset_id") from exc

    leaks = [leak] if leak else []
    readings = site.generate_readings(
        hours=max(4, payload.duration_hours + 2),
        leaks=leaks,
        wind_shift_deg=payload.wind_shift_deg,
        now=now,
    )
    latest = site.latest_readings(readings)
    weather = site.weather_at(now, wind_shift_deg=payload.wind_shift_deg)
    alerts = detect_alerts(
        readings,
        site.sensors,
        site.assets,
        generated_at=now,
        known_leaks=leaks,
        status_lookup=site.alert_status,
        wind_direction_deg=weather.wind_direction_deg,
    )
    return ScenarioResponse(leak_event=leak, alerts=alerts, kpis=build_kpis(latest, alerts, leaks))


@app.patch("/api/alerts/{alert_id}")
def update_alert(alert_id: str, payload: AlertUpdate) -> dict[str, str]:
    site.update_alert_status(alert_id, payload.status)
    alert_history.record(alert_id=alert_id, event=payload.status, actor="operator")  # type: ignore[arg-type]
    return {"id": alert_id, "status": payload.status}


@app.get("/api/alerts/{alert_id}/history", response_model=list[AlertHistoryRecord])
def get_alert_history(alert_id: str) -> list[AlertHistoryRecord]:
    return alert_history.for_alert(alert_id)


@app.get("/api/alerts/history", response_model=list[AlertHistoryRecord])
def get_recent_alert_history(limit: int = 50) -> list[AlertHistoryRecord]:
    return alert_history.recent(limit=min(max(limit, 1), 200))


@app.get("/api/reports/emissions")
def get_emissions_report(window: Literal["daily", "weekly"] = "daily") -> dict[str, object]:
    now = utc_now_floor()
    leak = site.default_leak(now)
    readings = site.generate_readings(hours=24 if window == "daily" else 72, leaks=[leak], now=now)
    weather = site.weather_at(now)
    alerts = detect_alerts(
        readings,
        site.sensors,
        site.assets,
        generated_at=now,
        known_leaks=[leak],
        wind_direction_deg=weather.wind_direction_deg,
    )
    return {"report": build_emissions_report(alerts, generated_at=now, window=window), "alerts": alerts}


@app.get("/api/reports/emissions.csv")
def get_emissions_report_csv(window: Literal["daily", "weekly"] = "daily") -> Response:
    now = utc_now_floor()
    leak = site.default_leak(now)
    readings = site.generate_readings(hours=24 if window == "daily" else 72, leaks=[leak], now=now)
    weather = site.weather_at(now)
    alerts = detect_alerts(
        readings,
        site.sensors,
        site.assets,
        generated_at=now,
        known_leaks=[leak],
        wind_direction_deg=weather.wind_direction_deg,
    )
    report = build_emissions_report(alerts, generated_at=now, window=window)
    csv_body = report_to_csv(report, alerts)
    return Response(
        content=csv_body,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="methaneguard-{window}-report.csv"'},
    )


@app.post("/api/chat", response_model=ChatResponse)
def chat_with_copilot(payload: ChatRequest) -> ChatResponse:
    return get_copilot_service().chat(payload)


@app.post("/api/chat/stream")
async def chat_with_copilot_stream(payload: ChatRequest) -> StreamingResponse:
    """Server-sent events. First emits 'meta' (citations, tool_trace, route),
    then a series of 'token' events, then 'done'."""
    service = get_copilot_service()
    response = await asyncio.to_thread(service.chat, payload)

    async def event_stream():
        meta = {
            "route": response.route,
            "used_live_context": response.used_live_context,
            "citations": [citation.model_dump(mode="json") for citation in response.citations],
            "tool_trace": [trace.model_dump(mode="json") for trace in response.tool_trace],
            "suggested_questions": response.suggested_questions,
            "model": response.model,
            "offline_mode": response.offline_mode,
            "rewritten_query": response.rewritten_query,
            "groundedness": response.groundedness.model_dump(mode="json") if response.groundedness else None,
        }
        yield f"event: meta\ndata: {json.dumps(meta)}\n\n"

        text = response.answer
        # Word-level chunking gives a streaming feel even when the upstream model wasn't streamed.
        words = text.split(" ")
        for i, word in enumerate(words):
            chunk = word + (" " if i < len(words) - 1 else "")
            yield f"event: token\ndata: {json.dumps({'text': chunk})}\n\n"
            await asyncio.sleep(0.012)

        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.get("/api/copilot/sources", response_model=list[SourceSummary])
def get_copilot_sources() -> list[SourceSummary]:
    return get_copilot_service().sources()


def get_copilot_service() -> CopilotService:
    return CopilotService(dashboard_loader=lambda: get_dashboard(), knowledge_base=get_default_knowledge_base())


def build_kpis(latest_readings, alerts, leaks) -> KpiSummary:
    estimated_kg_day = round(sum(alert.emission_rate_kg_hr for alert in alerts) * 24, 2)
    avoided_cost = round(sum(alert.avoided_cost_usd_day for alert in alerts), 2)
    return KpiSummary(
        active_sensors=sum(1 for sensor in site.sensors if sensor.status == "online"),
        open_alerts=sum(1 for alert in alerts if alert.status == "open"),
        highest_methane_ppm=round(max(reading.methane_ppm for reading in latest_readings), 3),
        estimated_methane_kg_day=estimated_kg_day,
        avoided_cost_usd_day=avoided_cost,
        mean_detection_minutes=detection_latency_minutes(leaks, alerts),
    )
