export type Severity = "low" | "moderate" | "high" | "critical";
export type AlertStatus = "open" | "acknowledged" | "resolved";
export type SensorHealth = "healthy" | "degraded" | "offline";

export interface Sensor {
  id: string;
  name: string;
  sensor_type: "fixed" | "drone" | "mobile";
  asset_id: string;
  lat: number;
  lon: number;
  elevation_m: number;
  status: "online" | "maintenance" | "offline";
}

export interface Asset {
  id: string;
  name: string;
  asset_type: "wellhead" | "pipeline" | "compressor" | "separator" | "tank";
  lat: number;
  lon: number;
  risk_score: number;
  operator: string;
}

export interface WeatherSnapshot {
  timestamp: string;
  wind_speed_mps: number;
  wind_direction_deg: number;
  temperature_c: number;
  humidity_pct: number;
}

export interface SensorReading {
  timestamp: string;
  sensor_id: string;
  methane_ppm: number;
  pressure_kpa: number;
  temperature_c: number;
  wind_speed_mps: number;
  wind_direction_deg: number;
  battery_pct: number;
  signal_strength: number;
  status: "normal" | "warning" | "alarm";
  last_seen_minutes: number;
  drift_flag: boolean;
  health: SensorHealth;
}

export interface Alert {
  id: string;
  timestamp: string;
  title: string;
  severity: Severity;
  status: AlertStatus;
  sensor_ids: string[];
  probable_asset_id: string;
  estimated_lat: number;
  estimated_lon: number;
  confidence: number;
  methane_ppm_peak: number;
  emission_rate_kg_hr: number;
  avoided_cost_usd_day: number;
  recommended_action: string;
  wind_direction_deg: number | null;
  super_emitter: boolean;
}

export interface AlertHistoryRecord {
  id: string;
  alert_id: string;
  timestamp: string;
  event: "opened" | "acknowledged" | "resolved" | "reopened" | "note";
  actor: string;
  note: string | null;
  payload: Record<string, string | number | boolean | null>;
}

export interface KpiSummary {
  active_sensors: number;
  open_alerts: number;
  highest_methane_ppm: number;
  estimated_methane_kg_day: number;
  avoided_cost_usd_day: number;
  mean_detection_minutes: number;
}

export interface TelemetryPoint {
  timestamp: string;
  methane_ppm_avg: number;
  methane_ppm_max: number;
  wind_speed_mps: number;
  active_alerts: number;
}

export interface EmissionsReport {
  window: "daily" | "weekly";
  generated_at: string;
  period_start: string;
  period_end: string;
  detected_events: number;
  methane_kg_estimated: number;
  co2e_tonnes_20yr: number;
  gas_value_usd: number;
  avoided_penalty_usd: number;
  narrative: string;
}

export interface SiteResponse {
  assets: Asset[];
  sensors: Sensor[];
}

export interface DashboardResponse {
  site: SiteResponse;
  weather: WeatherSnapshot;
  latest_readings: SensorReading[];
  timeseries: TelemetryPoint[];
  alerts: Alert[];
  kpis: KpiSummary;
  report: EmissionsReport;
}

export interface ScenarioPayload {
  source_asset_id: string;
  emission_rate_kg_hr: number;
  duration_hours: number;
  wind_shift_deg: number;
}

export interface ScenarioResponse {
  leak_event: {
    id: string;
    source_asset_id: string;
    emission_rate_kg_hr: number;
    started_at: string;
    description: string;
  } | null;
  alerts: Alert[];
  kpis: KpiSummary;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface Citation {
  id: string;
  title: string;
  source_type: "markdown" | "pdf" | "live";
  source_path: string;
  section_title?: string | null;
  page_number?: number | null;
  topic?: string | null;
  score: number;
  snippet: string;
}

export interface ToolTrace {
  name: string;
  summary: string;
  details?: Record<string, unknown>;
}

export interface Groundedness {
  grounded: boolean;
  confidence: number;
  notes: string | null;
}

export interface ChatResponse {
  answer: string;
  route: "live_dashboard" | "domain_rag" | "hybrid" | "scenario";
  used_live_context: boolean;
  citations: Citation[];
  tool_trace: ToolTrace[];
  suggested_questions: string[];
  model: string;
  offline_mode: boolean;
  rewritten_query?: string | null;
  groundedness?: Groundedness | null;
}
