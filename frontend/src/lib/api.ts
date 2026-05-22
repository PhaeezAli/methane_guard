import type {
  AlertHistoryRecord,
  AlertStatus,
  ChatMessage,
  ChatResponse,
  DashboardResponse,
  ScenarioPayload,
  ScenarioResponse
} from "./types";

export const API_BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers ?? {})
    },
    ...options
  });

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status} ${response.statusText}`);
  }

  return response.json() as Promise<T>;
}

export function getDashboard(): Promise<DashboardResponse> {
  return request<DashboardResponse>("/api/dashboard");
}

export function runScenario(payload: ScenarioPayload): Promise<ScenarioResponse> {
  return request<ScenarioResponse>("/api/scenarios", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function updateAlertStatus(alertId: string, status: AlertStatus): Promise<{ id: string; status: AlertStatus }> {
  return request<{ id: string; status: AlertStatus }>(`/api/alerts/${alertId}`, {
    method: "PATCH",
    body: JSON.stringify({ status })
  });
}

export function getAlertHistory(alertId: string): Promise<AlertHistoryRecord[]> {
  return request<AlertHistoryRecord[]>(`/api/alerts/${alertId}/history`);
}

export function getRecentAlertHistory(limit = 50): Promise<AlertHistoryRecord[]> {
  return request<AlertHistoryRecord[]>(`/api/alerts/history?limit=${limit}`);
}

export function reportCsvUrl(window: "daily" | "weekly" = "daily"): string {
  return `${API_BASE}/api/reports/emissions.csv?window=${window}`;
}

export function sendChatMessage(message: string, history: ChatMessage[]): Promise<ChatResponse> {
  return request<ChatResponse>("/api/chat", {
    method: "POST",
    body: JSON.stringify({
      message,
      history,
      include_live_context: true
    })
  });
}

export interface StreamChunk {
  type: "meta" | "token" | "done";
  data: unknown;
}

export async function streamChatMessage(
  message: string,
  history: ChatMessage[],
  onChunk: (chunk: StreamChunk) => void,
  signal?: AbortSignal
): Promise<void> {
  const response = await fetch(`${API_BASE}/api/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, history, include_live_context: true }),
    signal
  });

  if (!response.ok || !response.body) {
    throw new Error(`Stream failed: ${response.status} ${response.statusText}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let separatorIdx;
    while ((separatorIdx = buffer.indexOf("\n\n")) >= 0) {
      const rawEvent = buffer.slice(0, separatorIdx);
      buffer = buffer.slice(separatorIdx + 2);

      const lines = rawEvent.split("\n");
      let event = "token";
      let dataLine = "";
      for (const line of lines) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        else if (line.startsWith("data:")) dataLine += line.slice(5).trim();
      }
      if (!dataLine) continue;
      try {
        onChunk({ type: event as StreamChunk["type"], data: JSON.parse(dataLine) });
      } catch {
        // ignore malformed event
      }
    }
  }
}
