import { FormEvent, useState } from "react";
import { FlaskConical, Play, RotateCcw } from "lucide-react";

import type { Asset, ScenarioPayload, ScenarioResponse } from "../lib/types";

interface ScenarioControlsProps {
  assets: Asset[];
  onRun: (payload: ScenarioPayload) => Promise<ScenarioResponse>;
}

export function ScenarioControls({ assets, onRun }: ScenarioControlsProps) {
  const [sourceAssetId, setSourceAssetId] = useState("COMP-01");
  const [emissionRate, setEmissionRate] = useState(42);
  const [durationHours, setDurationHours] = useState(8);
  const [windShiftDeg, setWindShiftDeg] = useState(0);
  const [result, setResult] = useState<ScenarioResponse | null>(null);
  const [running, setRunning] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setRunning(true);
    try {
      const response = await onRun({
        source_asset_id: sourceAssetId,
        emission_rate_kg_hr: emissionRate,
        duration_hours: durationHours,
        wind_shift_deg: windShiftDeg
      });
      setResult(response);
    } finally {
      setRunning(false);
    }
  }

  function resetScenario() {
    setEmissionRate(42);
    setDurationHours(8);
    setWindShiftDeg(0);
    setResult(null);
  }

  return (
    <section className="panel scenario-panel">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">Demo laboratory</p>
          <h2>Leak scenario injection</h2>
        </div>
        <FlaskConical size={19} />
      </div>
      <form onSubmit={handleSubmit} className="scenario-form">
        <label>
          Source asset
          <select value={sourceAssetId} onChange={(event) => setSourceAssetId(event.target.value)}>
            {assets.map((asset) => (
              <option value={asset.id} key={asset.id}>
                {asset.id} - {asset.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Emission rate
          <input
            type="range"
            min="0"
            max="120"
            value={emissionRate}
            onChange={(event) => setEmissionRate(Number(event.target.value))}
          />
          <span>{emissionRate} kg/hr</span>
        </label>
        <label>
          Duration
          <input
            type="number"
            min="1"
            max="72"
            value={durationHours}
            onChange={(event) => setDurationHours(Number(event.target.value))}
          />
        </label>
        <label>
          Wind shift
          <input
            type="range"
            min="-90"
            max="90"
            value={windShiftDeg}
            onChange={(event) => setWindShiftDeg(Number(event.target.value))}
          />
          <span>{windShiftDeg} deg</span>
        </label>
        <div className="scenario-actions">
          <button type="submit" title="Run leak scenario" disabled={running}>
            <Play size={15} />
            {running ? "Running" : "Run"}
          </button>
          <button type="button" title="Reset scenario" onClick={resetScenario}>
            <RotateCcw size={15} />
            Reset
          </button>
        </div>
      </form>
      {result ? (
        <div className="scenario-result">
          <strong>{result.alerts.length} alert(s) generated</strong>
          <span>
            Peak response: {result.kpis.highest_methane_ppm.toFixed(2)} ppm, {result.kpis.estimated_methane_kg_day.toFixed(0)} kg/day
          </span>
        </div>
      ) : null}
    </section>
  );
}
