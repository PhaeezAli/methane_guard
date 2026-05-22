import { FormEvent, useMemo, useState } from "react";
import {
  Bot,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Database,
  RadioTower,
  Search,
  Send,
  Sparkles,
  Workflow
} from "lucide-react";

import { streamChatMessage } from "../lib/api";
import type {
  ChatMessage,
  ChatResponse,
  Citation,
  Groundedness,
  ToolTrace
} from "../lib/types";
import { CitationDrawer } from "./CitationDrawer";

interface ConversationItem extends ChatMessage {
  citations?: Citation[];
  route?: ChatResponse["route"];
  offlineMode?: boolean;
  toolTrace?: ToolTrace[];
  rewrittenQuery?: string | null;
  groundedness?: Groundedness | null;
  streaming?: boolean;
}

const starterPrompts = [
  "Why is there an alert near COMP-01?",
  "What does OOOOb require for continuous monitoring?",
  "Explain CO2e on a 20-year basis.",
  "Simulate a 70 kg/hr leak at PIPE-4A."
];

const routeLabels: Record<ChatResponse["route"], string> = {
  live_dashboard: "Live",
  domain_rag: "RAG",
  hybrid: "Hybrid",
  scenario: "Scenario"
};

export function CopilotPanel() {
  const [conversation, setConversation] = useState<ConversationItem[]>([
    {
      role: "assistant",
      content:
        "Ask me about the current alert, sensor behavior, methane/CO2e, LDAR response, ESG reporting, or leak scenarios."
    }
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [activeCitation, setActiveCitation] = useState<Citation | null>(null);
  const [tracesExpanded, setTracesExpanded] = useState<Record<number, boolean>>({});

  const chatHistory = useMemo(
    () =>
      conversation
        .filter((item) => item.role === "user" || item.role === "assistant")
        .slice(-8)
        .map(({ role, content }) => ({ role, content })),
    [conversation]
  );

  async function submitMessage(message: string) {
    const trimmed = message.trim();
    if (!trimmed || loading) return;

    const userTurn: ConversationItem = { role: "user", content: trimmed };
    const placeholder: ConversationItem = { role: "assistant", content: "", streaming: true };
    setConversation((current) => [...current, userTurn, placeholder]);
    setInput("");
    setLoading(true);

    let accumulated = "";
    let metaApplied = false;

    try {
      await streamChatMessage(trimmed, chatHistory, (chunk) => {
        if (chunk.type === "meta") {
          const meta = chunk.data as ChatResponse;
          metaApplied = true;
          setConversation((current) => {
            const next = [...current];
            const last = next[next.length - 1];
            next[next.length - 1] = {
              ...last,
              citations: meta.citations,
              route: meta.route,
              offlineMode: meta.offline_mode,
              toolTrace: meta.tool_trace,
              rewrittenQuery: meta.rewritten_query ?? null,
              groundedness: meta.groundedness ?? null
            };
            return next;
          });
        } else if (chunk.type === "token") {
          const payload = chunk.data as { text: string };
          accumulated += payload.text;
          setConversation((current) => {
            const next = [...current];
            next[next.length - 1] = { ...next[next.length - 1], content: accumulated };
            return next;
          });
        } else if (chunk.type === "done") {
          setConversation((current) => {
            const next = [...current];
            next[next.length - 1] = { ...next[next.length - 1], streaming: false };
            return next;
          });
        }
      });
    } catch (error) {
      setConversation((current) => {
        const next = [...current];
        next[next.length - 1] = {
          ...next[next.length - 1],
          content: error instanceof Error ? error.message : "Copilot request failed. Check the API server.",
          streaming: false
        };
        return next;
      });
      if (!metaApplied) {
        // nothing else to do
      }
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    submitMessage(input);
  }

  function toggleTrace(index: number) {
    setTracesExpanded((current) => ({ ...current, [index]: !current[index] }));
  }

  return (
    <section className="panel copilot-panel">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">MethaneGuard Copilot</p>
          <h2>Ask the dashboard</h2>
        </div>
        <ModelChip conversation={conversation} />
      </div>

      <div className="prompt-row">
        {starterPrompts.map((prompt) => (
          <button title={prompt} key={prompt} onClick={() => submitMessage(prompt)} disabled={loading}>
            {prompt}
          </button>
        ))}
      </div>

      <div className="chat-log" aria-live="polite">
        {conversation.map((item, index) => (
          <article className={`chat-message chat-${item.role}`} key={`${item.role}-${index}`}>
            <div className="chat-avatar" aria-hidden="true">
              {item.role === "assistant" ? <Bot size={16} /> : <span>You</span>}
            </div>
            <div className="chat-bubble">
              <p className={item.streaming && !item.content ? "chat-thinking" : ""}>
                {item.content || (item.streaming ? "Thinking..." : "")}
                {item.streaming && item.content ? <span className="caret">|</span> : null}
              </p>

              {item.rewrittenQuery ? (
                <div className="chat-rewrite">
                  <Search size={12} />
                  <span>Search query: <em>{item.rewrittenQuery}</em></span>
                </div>
              ) : null}

              {item.route ? (
                <div className="chat-meta">
                  <span>
                    {item.route === "live_dashboard" || item.route === "hybrid" || item.route === "scenario" ? (
                      <RadioTower size={13} />
                    ) : (
                      <Database size={13} />
                    )}
                    {routeLabels[item.route]}
                  </span>
                  {item.offlineMode ? <span>Deterministic fallback</span> : null}
                  {item.groundedness ? (
                    <span
                      className={`groundedness ${item.groundedness.grounded ? "grounded" : "ungrounded"}`}
                      title={item.groundedness.notes ?? ""}
                    >
                      <CheckCircle2 size={12} />
                      {item.groundedness.grounded ? "Grounded" : "Partial"} ({item.groundedness.confidence.toFixed(2)})
                    </span>
                  ) : null}
                </div>
              ) : null}

              {item.citations?.length ? (
                <div className="citation-row">
                  {item.citations.slice(0, 6).map((citation) => (
                    <button
                      title={citation.snippet}
                      key={citation.id}
                      onClick={() => setActiveCitation(citation)}
                      className="citation-chip"
                    >
                      {citation.source_type === "live" ? "Live" : citation.title}
                      {citation.section_title ? ` · ${citation.section_title}` : ""}
                      {citation.page_number ? ` p.${citation.page_number}` : ""}
                    </button>
                  ))}
                </div>
              ) : null}

              {item.toolTrace?.length ? (
                <div className="tool-trace">
                  <button
                    className="trace-toggle"
                    onClick={() => toggleTrace(index)}
                    title="Toggle pipeline trace"
                  >
                    <Workflow size={12} />
                    Pipeline ({item.toolTrace.length})
                    {tracesExpanded[index] ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
                  </button>
                  {tracesExpanded[index] ? (
                    <ol className="trace-steps">
                      {item.toolTrace.map((trace, traceIdx) => (
                        <li key={`${trace.name}-${traceIdx}`}>
                          <strong>{trace.name}</strong>
                          <p>{trace.summary}</p>
                          {trace.details && Object.keys(trace.details).length > 0 ? (
                            <pre>{JSON.stringify(trace.details, null, 2)}</pre>
                          ) : null}
                        </li>
                      ))}
                    </ol>
                  ) : null}
                </div>
              ) : null}
            </div>
          </article>
        ))}
      </div>

      <form className="chat-form" onSubmit={handleSubmit}>
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Ask about alerts, methane, LDAR, CO2e, or scenarios"
          disabled={loading}
        />
        <button title="Send copilot message" type="submit" disabled={loading || !input.trim()}>
          <Send size={16} />
          Send
        </button>
      </form>

      <CitationDrawer citation={activeCitation} onClose={() => setActiveCitation(null)} />
    </section>
  );
}

function ModelChip({ conversation }: { conversation: ConversationItem[] }) {
  const latest = [...conversation].reverse().find((item) => item.role === "assistant" && item.route);
  const label = latest?.offlineMode ? "Offline demo" : latest ? "Groq · live" : "RAG ready";
  return (
    <div className="copilot-model-chip">
      <Sparkles size={15} />
      <span>{label}</span>
    </div>
  );
}
