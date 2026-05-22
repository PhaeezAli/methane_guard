import { useState } from "react";
import { AlertTriangle, CheckCircle2, ClipboardList, Eye, RadioTower, Zap } from "lucide-react";

import { getAlertHistory } from "../lib/api";
import type { Alert, AlertHistoryRecord, AlertStatus } from "../lib/types";
import { SeverityBadge, StatusBadge } from "./SeverityBadge";

interface AlertPanelProps {
  alerts: Alert[];
  onStatusChange: (alertId: string, status: AlertStatus) => void;
}

export function AlertPanel({ alerts, onStatusChange }: AlertPanelProps) {
  const [expanded, setExpanded] = useState<string | null>(null);
  const [historyMap, setHistoryMap] = useState<Record<string, AlertHistoryRecord[]>>({});
  const [loadingHistory, setLoadingHistory] = useState<string | null>(null);

  async function toggleHistory(alertId: string) {
    if (expanded === alertId) {
      setExpanded(null);
      return;
    }
    setExpanded(alertId);
    if (!historyMap[alertId]) {
      try {
        setLoadingHistory(alertId);
        const history = await getAlertHistory(alertId);
        setHistoryMap((current) => ({ ...current, [alertId]: history }));
      } catch {
        setHistoryMap((current) => ({ ...current, [alertId]: [] }));
      } finally {
        setLoadingHistory(null);
      }
    }
  }

  return (
    <section className="panel alert-panel">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">Incident queue</p>
          <h2>Active methane alerts</h2>
        </div>
        <RadioTower size={19} />
      </div>

      {alerts.length === 0 ? (
        <div className="empty-state">
          <CheckCircle2 size={28} />
          <p>No leak patterns detected in the current replay window.</p>
        </div>
      ) : (
        <div className="alert-list">
          {alerts.map((alert) => (
            <article className={`alert-card ${alert.super_emitter ? "alert-super" : ""}`} key={alert.id}>
              <div className="alert-title-row">
                <div>
                  <h3>
                    <AlertTriangle size={17} />
                    {alert.title}
                  </h3>
                  <p>{new Date(alert.timestamp).toLocaleString()}</p>
                </div>
                <div className="badge-row">
                  {alert.super_emitter ? (
                    <span className="super-emitter-badge-text" title="≥100 kg/hr — OOOOb 5-day clock">
                      <Zap size={12} /> Super-emitter
                    </span>
                  ) : null}
                  <SeverityBadge severity={alert.severity} />
                  <StatusBadge status={alert.status} />
                </div>
              </div>
              <div className="alert-grid">
                <span>
                  Peak <strong>{alert.methane_ppm_peak.toFixed(2)} ppm</strong>
                </span>
                <span>
                  Rate <strong>{alert.emission_rate_kg_hr.toFixed(1)} kg/hr</strong>
                </span>
                <span>
                  Value at risk <strong>${Math.round(alert.avoided_cost_usd_day).toLocaleString()}/day</strong>
                </span>
                <span>
                  Sensors <strong>{alert.sensor_ids.join(", ")}</strong>
                </span>
              </div>
              <p className="recommendation">{alert.recommended_action}</p>
              <div className="alert-actions">
                <button title="Acknowledge alert" onClick={() => onStatusChange(alert.id, "acknowledged")}>
                  <Eye size={15} />
                  Acknowledge
                </button>
                <button title="Resolve alert" onClick={() => onStatusChange(alert.id, "resolved")}>
                  <CheckCircle2 size={15} />
                  Resolve
                </button>
                <button title="Show audit history" onClick={() => toggleHistory(alert.id)}>
                  <ClipboardList size={15} />
                  History
                </button>
              </div>
              {expanded === alert.id ? (
                <div className="alert-history">
                  {loadingHistory === alert.id ? (
                    <p>Loading history…</p>
                  ) : historyMap[alert.id]?.length ? (
                    <ol>
                      {historyMap[alert.id].map((record) => (
                        <li key={record.id}>
                          <span className={`history-event history-${record.event}`}>{record.event}</span>
                          <time>{new Date(record.timestamp).toLocaleString()}</time>
                          <em>{record.actor}</em>
                          {record.note ? <p>{record.note}</p> : null}
                        </li>
                      ))}
                    </ol>
                  ) : (
                    <p className="empty-history">No history yet. Acknowledge or resolve to start the audit trail.</p>
                  )}
                </div>
              ) : null}
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
