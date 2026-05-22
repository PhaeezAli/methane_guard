import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  CloudSun,
  DollarSign,
  Gauge,
  Moon,
  RefreshCcw,
  ShieldCheck,
  Sun,
  Wind
} from "lucide-react";

import { AlertPanel } from "./components/AlertPanel";
import { CopilotPanel } from "./components/CopilotPanel";
import { FieldMap } from "./components/FieldMap";
import { MetricCard } from "./components/MetricCard";
import { ReportPanel } from "./components/ReportPanel";
import { ScenarioControls } from "./components/ScenarioControls";
import { SensorTable } from "./components/SensorTable";
import { TelemetryChart } from "./components/TelemetryChart";
import { getDashboard, runScenario, updateAlertStatus } from "./lib/api";
import type { AlertStatus, DashboardResponse, ScenarioPayload, ScenarioResponse } from "./lib/types";

type Theme = "light" | "dark";

function formatCurrency(value: number) {
  return `$${Math.round(value).toLocaleString()}`;
}

function initialTheme(): Theme {
  if (typeof window === "undefined") return "light";
  const saved = window.localStorage.getItem("methaneguard-theme");
  if (saved === "light" || saved === "dark") return saved;
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function App() {
  const [dashboard, setDashboard] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [theme, setTheme] = useState<Theme>(initialTheme);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    window.localStorage.setItem("methaneguard-theme", theme);
  }, [theme]);

  async function loadDashboard(isRefresh = false) {
    setError(null);
    isRefresh ? setRefreshing(true) : setLoading(true);
    try {
      const data = await getDashboard();
      setDashboard(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to reach MethaneGuard API");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }

  useEffect(() => {
    loadDashboard();
    const timer = window.setInterval(() => loadDashboard(true), 30000);
    return () => window.clearInterval(timer);
  }, []);

  async function handleAlertStatus(alertId: string, status: AlertStatus) {
    await updateAlertStatus(alertId, status);
    setDashboard((current) => {
      if (!current) return current;
      return {
        ...current,
        alerts: current.alerts.map((alert) => (alert.id === alertId ? { ...alert, status } : alert)),
        kpis: {
          ...current.kpis,
          open_alerts: current.alerts.filter((alert) => (alert.id === alertId ? status : alert.status) === "open").length
        }
      };
    });
  }

  async function handleScenario(payload: ScenarioPayload): Promise<ScenarioResponse> {
    return runScenario(payload);
  }

  const lastUpdated = useMemo(() => {
    if (!dashboard) return "";
    return new Date(dashboard.weather.timestamp).toLocaleString([], {
      hour: "2-digit",
      minute: "2-digit",
      month: "short",
      day: "numeric"
    });
  }, [dashboard]);

  if (loading) {
    return (
      <main className="app-shell loading-shell">
        <div className="loading-card">
          <Activity size={28} />
          <strong>Loading MethaneGuard AI</strong>
          <span>Starting telemetry replay and anomaly scoring.</span>
        </div>
      </main>
    );
  }

  if (error || !dashboard) {
    return (
      <main className="app-shell loading-shell">
        <div className="loading-card error-card">
          <AlertTriangle size={28} />
          <strong>API connection failed</strong>
          <span>{error}</span>
          <button title="Retry dashboard request" onClick={() => loadDashboard()}>
            <RefreshCcw size={15} />
            Retry
          </button>
        </div>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">MethaneGuard AI</p>
          <h1>Oilfield emissions command center</h1>
        </div>
        <div className="topbar-actions">
          <span>
            <CloudSun size={15} />
            {dashboard.weather.temperature_c.toFixed(1)} C
          </span>
          <span>
            <Wind size={15} />
            {dashboard.weather.wind_speed_mps.toFixed(1)} m/s · {Math.round(dashboard.weather.wind_direction_deg)}°
          </span>
          <button
            title={theme === "light" ? "Switch to dark mode" : "Switch to light mode"}
            className="theme-toggle"
            onClick={() => setTheme(theme === "light" ? "dark" : "light")}
          >
            {theme === "light" ? <Moon size={15} /> : <Sun size={15} />}
            {theme === "light" ? "Dark" : "Light"}
          </button>
          <button title="Refresh telemetry" onClick={() => loadDashboard(true)} disabled={refreshing}>
            <RefreshCcw size={15} />
            {refreshing ? "Refreshing" : "Refresh"}
          </button>
        </div>
      </header>

      <section className="status-strip">
        <MetricCard
          icon={ShieldCheck}
          label="Active sensors"
          value={`${dashboard.kpis.active_sensors}`}
          detail={`Last update ${lastUpdated}`}
          tone="good"
        />
        <MetricCard
          icon={AlertTriangle}
          label="Open alerts"
          value={`${dashboard.kpis.open_alerts}`}
          detail="Incident workflow queue"
          tone={dashboard.kpis.open_alerts ? "danger" : "good"}
        />
        <MetricCard
          icon={Gauge}
          label="Peak CH4"
          value={`${dashboard.kpis.highest_methane_ppm.toFixed(2)} ppm`}
          detail="Latest sensor snapshot"
          tone={dashboard.kpis.highest_methane_ppm > 4 ? "warn" : "neutral"}
        />
        <MetricCard
          icon={DollarSign}
          label="Daily value at risk"
          value={formatCurrency(dashboard.kpis.avoided_cost_usd_day)}
          detail={`${dashboard.kpis.estimated_methane_kg_day.toFixed(0)} kg CH4/day`}
          tone="warn"
        />
      </section>

      <section className="main-grid">
        <FieldMap
          assets={dashboard.site.assets}
          sensors={dashboard.site.sensors}
          readings={dashboard.latest_readings}
          alerts={dashboard.alerts}
          weather={dashboard.weather}
        />
        <AlertPanel alerts={dashboard.alerts} onStatusChange={handleAlertStatus} />
      </section>

      <section className="copilot-grid">
        <CopilotPanel />
      </section>

      <section className="analytics-grid">
        <TelemetryChart points={dashboard.timeseries} />
        <ReportPanel report={dashboard.report} />
      </section>

      <section className="bottom-grid">
        <SensorTable sensors={dashboard.site.sensors} readings={dashboard.latest_readings} />
        <ScenarioControls assets={dashboard.site.assets} onRun={handleScenario} />
      </section>
    </main>
  );
}

export default App;
