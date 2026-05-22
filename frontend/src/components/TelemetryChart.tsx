import { Area, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import type { TelemetryPoint } from "../lib/types";

function formatTime(value: string) {
  return new Date(value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export function TelemetryChart({ points }: { points: TelemetryPoint[] }) {
  const chartData = points.map((point) => ({
    ...point,
    time: formatTime(point.timestamp)
  }));
  const methaneValues = points.flatMap((point) => [point.methane_ppm_avg, point.methane_ppm_max]);
  const yMin = Math.max(1.4, Math.min(...methaneValues) - 0.2);
  const yMax = Math.max(2.4, Math.max(...methaneValues) + 0.35);

  return (
    <section className="panel chart-panel">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">Telemetry replay</p>
          <h2>Methane concentration trend</h2>
        </div>
        <span className="panel-chip">15 min cadence</span>
      </div>
      <div className="chart-frame">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={chartData} margin={{ top: 12, right: 18, left: -14, bottom: 4 }}>
            <defs>
              <linearGradient id="avgMethane" x1="0" x2="0" y1="0" y2="1">
                <stop offset="0%" stopColor="#18756c" stopOpacity={0.45} />
                <stop offset="100%" stopColor="#18756c" stopOpacity={0.03} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="#d8e1df" strokeDasharray="4 4" vertical={false} />
            <XAxis dataKey="time" minTickGap={24} tick={{ fill: "#60706c", fontSize: 12 }} />
            <YAxis tick={{ fill: "#60706c", fontSize: 12 }} domain={[yMin, yMax]} />
            <Tooltip
              contentStyle={{ borderRadius: 8, border: "1px solid #cddad7", boxShadow: "0 16px 40px rgba(7, 31, 27, 0.12)" }}
              labelStyle={{ color: "#132522", fontWeight: 700 }}
            />
            <Area
              type="monotone"
              dataKey="methane_ppm_avg"
              name="Average ppm"
              stroke="#18756c"
              fill="url(#avgMethane)"
              strokeWidth={2}
            />
            <Line
              type="monotone"
              dataKey="methane_ppm_max"
              name="Peak ppm"
              stroke="#c8522b"
              strokeWidth={2.4}
              dot={false}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
