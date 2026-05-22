import { MapPin, Navigation, Zap } from "lucide-react";

import type { Alert, Asset, Sensor, SensorReading, WeatherSnapshot } from "../lib/types";

interface FieldMapProps {
  assets: Asset[];
  sensors: Sensor[];
  readings: SensorReading[];
  alerts: Alert[];
  weather: WeatherSnapshot;
}

interface Projected {
  x: number;
  y: number;
}

function buildProjector(assets: Asset[], sensors: Sensor[]) {
  const lats = [...assets.map((item) => item.lat), ...sensors.map((item) => item.lat)];
  const lons = [...assets.map((item) => item.lon), ...sensors.map((item) => item.lon)];
  const minLat = Math.min(...lats) - 0.004;
  const maxLat = Math.max(...lats) + 0.004;
  const minLon = Math.min(...lons) - 0.004;
  const maxLon = Math.max(...lons) + 0.004;
  return (lat: number, lon: number): Projected => ({
    x: ((lon - minLon) / (maxLon - minLon)) * 90 + 5,
    y: 95 - ((lat - minLat) / (maxLat - minLat)) * 90
  });
}

function readingFor(sensorId: string, readings: SensorReading[]) {
  return readings.find((reading) => reading.sensor_id === sensorId);
}

export function FieldMap({ assets, sensors, readings, alerts, weather }: FieldMapProps) {
  const project = buildProjector(assets, sensors);
  const activeAlert = alerts[0];
  const pipelineAssets = assets.filter((asset) => asset.asset_type === "pipeline" || asset.asset_type === "compressor");

  // Wind arrow: oriented along wind direction, anchored top-right corner.
  const windRad = (weather.wind_direction_deg * Math.PI) / 180;
  const windDx = Math.sin(windRad) * 6;
  const windDy = -Math.cos(windRad) * 6;
  const windCenter = { x: 88, y: 10 };

  // Plume cone: from estimated alert source, opening downwind.
  let plume: { center: Projected; dx: number; dy: number; widthAngle: number } | null = null;
  if (activeAlert) {
    const center = project(activeAlert.estimated_lat, activeAlert.estimated_lon);
    const plumeLength = 18 + Math.min(20, activeAlert.emission_rate_kg_hr / 8);
    plume = {
      center,
      dx: Math.sin(windRad) * plumeLength,
      dy: -Math.cos(windRad) * plumeLength,
      widthAngle: 26
    };
  }

  return (
    <section className="panel map-panel">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">Red Mesa demo field</p>
          <h2>Leak localization map</h2>
        </div>
        <div className="wind-chip">
          <Navigation size={15} />
          <span>
            Wind {weather.wind_speed_mps.toFixed(1)} m/s · {Math.round(weather.wind_direction_deg)}°
          </span>
        </div>
      </div>
      <div className="field-map" role="img" aria-label="Synthetic oilfield map with sensors, wind, and leak plume">
        <svg viewBox="0 0 100 100" preserveAspectRatio="none">
          <defs>
            <pattern id="grid" width="10" height="10" patternUnits="userSpaceOnUse">
              <path d="M 10 0 L 0 0 0 10" fill="none" stroke="#d8e1df" strokeWidth="0.35" />
            </pattern>
            <filter id="alertGlow" x="-80%" y="-80%" width="260%" height="260%">
              <feGaussianBlur stdDeviation="2.2" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
            <radialGradient id="plumeGradient" cx="0%" cy="50%" r="100%">
              <stop offset="0%" stopColor="rgba(184, 52, 52, 0.45)" />
              <stop offset="100%" stopColor="rgba(184, 52, 52, 0.0)" />
            </radialGradient>
            <marker id="arrowhead" markerWidth="6" markerHeight="6" refX="4" refY="3" orient="auto">
              <path d="M 0 0 L 5 3 L 0 6 z" fill="#2d6f9f" />
            </marker>
          </defs>
          <rect width="100" height="100" fill="url(#grid)" />
          <path
            d="M 12 72 C 31 57, 43 50, 58 44 S 78 32, 91 23"
            fill="none"
            stroke="#6c7f7a"
            strokeWidth="1.2"
            strokeDasharray="2 2"
          />

          {plume ? (
            <g className="plume-cone">
              <polygon
                points={plumeConePoints(plume)}
                fill="url(#plumeGradient)"
                stroke="rgba(184, 52, 52, 0.25)"
                strokeWidth="0.3"
              />
            </g>
          ) : null}

          {pipelineAssets.map((asset) => {
            const point = project(asset.lat, asset.lon);
            return <circle key={asset.id} cx={point.x} cy={point.y} r="2.5" className="asset-dot pipeline" />;
          })}
          {assets.map((asset) => {
            const point = project(asset.lat, asset.lon);
            return (
              <g key={asset.id}>
                <rect
                  x={point.x - 2.1}
                  y={point.y - 2.1}
                  width="4.2"
                  height="4.2"
                  rx="0.8"
                  className={`asset-dot asset-${asset.asset_type}`}
                />
                <text x={point.x + 3.2} y={point.y + 1.2} className="map-label">
                  {asset.id}
                </text>
              </g>
            );
          })}
          {sensors.map((sensor) => {
            const point = project(sensor.lat, sensor.lon);
            const reading = readingFor(sensor.id, readings);
            const showPpm = reading && reading.methane_ppm >= 2.55;
            return (
              <g key={sensor.id}>
                <circle
                  cx={point.x}
                  cy={point.y}
                  r={sensor.sensor_type === "drone" ? "2.2" : "1.7"}
                  className={`sensor-dot sensor-${reading?.status ?? "normal"}`}
                />
                {showPpm ? (
                  <text x={point.x + 2.4} y={point.y - 1.6} className="sensor-ppm-label">
                    {reading!.methane_ppm.toFixed(1)}
                  </text>
                ) : null}
              </g>
            );
          })}
          {activeAlert ? (
            <g>
              <circle
                cx={project(activeAlert.estimated_lat, activeAlert.estimated_lon).x}
                cy={project(activeAlert.estimated_lat, activeAlert.estimated_lon).y}
                r="8.5"
                className="alert-radius pulse"
                filter="url(#alertGlow)"
              />
              <circle
                cx={project(activeAlert.estimated_lat, activeAlert.estimated_lon).x}
                cy={project(activeAlert.estimated_lat, activeAlert.estimated_lon).y}
                r="2.6"
                className="alert-core"
              />
              {activeAlert.super_emitter ? (
                <g
                  transform={`translate(${
                    project(activeAlert.estimated_lat, activeAlert.estimated_lon).x + 3.5
                  } ${project(activeAlert.estimated_lat, activeAlert.estimated_lon).y - 3.5})`}
                >
                  <circle r="2" className="super-emitter-badge" />
                </g>
              ) : null}
            </g>
          ) : null}

          {/* Wind arrow */}
          <g className="wind-arrow">
            <line
              x1={windCenter.x - windDx}
              y1={windCenter.y - windDy}
              x2={windCenter.x + windDx}
              y2={windCenter.y + windDy}
              stroke="#2d6f9f"
              strokeWidth="1.1"
              markerEnd="url(#arrowhead)"
            />
            <text x={windCenter.x - 8} y={windCenter.y + 9} className="map-label">
              wind
            </text>
          </g>
        </svg>
      </div>
      <div className="map-footer">
        <span>
          <MapPin size={14} />{" "}
          {activeAlert ? `${Math.round(activeAlert.confidence * 100)}% confidence` : "No active plume"}
        </span>
        {activeAlert?.super_emitter ? (
          <span className="super-emitter-text">
            <Zap size={13} /> Super-emitter (OOOOb)
          </span>
        ) : null}
        <span>{sensors.length} sensors online</span>
      </div>
    </section>
  );
}

function plumeConePoints(plume: { center: Projected; dx: number; dy: number; widthAngle: number }): string {
  const { center, dx, dy, widthAngle } = plume;
  const baseAngle = Math.atan2(dy, dx);
  const halfRad = (widthAngle * Math.PI) / 360;
  const tipX = center.x + dx;
  const tipY = center.y + dy;
  const length = Math.sqrt(dx * dx + dy * dy);
  const leftX = center.x + Math.cos(baseAngle + halfRad) * length;
  const leftY = center.y + Math.sin(baseAngle + halfRad) * length;
  const rightX = center.x + Math.cos(baseAngle - halfRad) * length;
  const rightY = center.y + Math.sin(baseAngle - halfRad) * length;
  return [
    `${center.x},${center.y}`,
    `${leftX},${leftY}`,
    `${tipX},${tipY}`,
    `${rightX},${rightY}`
  ].join(" ");
}
