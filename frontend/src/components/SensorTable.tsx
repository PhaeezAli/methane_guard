import { AlertOctagon, Battery, BatteryLow, Clock, Signal, TrendingUp } from "lucide-react";

import type { Sensor, SensorReading } from "../lib/types";

interface SensorTableProps {
  sensors: Sensor[];
  readings: SensorReading[];
}

const healthClass: Record<string, string> = {
  healthy: "health-healthy",
  degraded: "health-degraded",
  offline: "health-offline"
};

export function SensorTable({ sensors, readings }: SensorTableProps) {
  const sorted = [...readings].sort((a, b) => b.methane_ppm - a.methane_ppm);
  const sensorById = new Map(sensors.map((sensor) => [sensor.id, sensor]));
  const degradedCount = readings.filter((reading) => reading.health !== "healthy").length;

  return (
    <section className="panel sensor-panel">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">Field network</p>
          <h2>Sensor health</h2>
        </div>
        <span className="panel-chip">
          {readings.length} feeds
          {degradedCount > 0 ? ` · ${degradedCount} degraded` : ""}
        </span>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Sensor</th>
              <th>Asset</th>
              <th>CH4</th>
              <th>Last seen</th>
              <th>Health</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((reading) => {
              const sensor = sensorById.get(reading.sensor_id);
              const lowBattery = reading.battery_pct < 70;
              return (
                <tr key={reading.sensor_id} className={healthClass[reading.health] ?? ""}>
                  <td>
                    <strong>{reading.sensor_id}</strong>
                    <span>{sensor?.name}</span>
                  </td>
                  <td>{sensor?.asset_id}</td>
                  <td>
                    <span className={`reading reading-${reading.status}`}>
                      {reading.methane_ppm.toFixed(2)} ppm
                    </span>
                    {reading.drift_flag ? (
                      <span className="drift-pill" title="Sensor drift detected">
                        <TrendingUp size={11} /> drift
                      </span>
                    ) : null}
                  </td>
                  <td>
                    <span className="last-seen" title="Minutes since last reading">
                      <Clock size={13} /> {reading.last_seen_minutes.toFixed(0)}m
                    </span>
                  </td>
                  <td>
                    <div className="health-icons">
                      <span title="Battery">
                        {lowBattery ? <BatteryLow size={14} /> : <Battery size={14} />}
                        {Math.round(reading.battery_pct)}%
                      </span>
                      <span title="Signal">
                        <Signal size={14} />
                        {Math.round(reading.signal_strength)}%
                      </span>
                      {reading.health !== "healthy" ? (
                        <span className={`status-pill status-${reading.health}`} title={`Sensor ${reading.health}`}>
                          <AlertOctagon size={11} /> {reading.health}
                        </span>
                      ) : null}
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
