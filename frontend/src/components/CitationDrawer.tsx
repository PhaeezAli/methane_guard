import { useEffect } from "react";
import { ExternalLink, FileText, RadioTower, X } from "lucide-react";

import type { Citation } from "../lib/types";

interface CitationDrawerProps {
  citation: Citation | null;
  onClose: () => void;
}

const sourceIcons = {
  markdown: FileText,
  pdf: FileText,
  live: RadioTower
} as const;

export function CitationDrawer({ citation, onClose }: CitationDrawerProps) {
  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }
    if (citation) window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [citation, onClose]);

  if (!citation) return null;
  const Icon = sourceIcons[citation.source_type] ?? FileText;

  return (
    <div className="drawer-overlay" role="dialog" aria-modal="true" onClick={onClose}>
      <aside className="drawer" onClick={(event) => event.stopPropagation()}>
        <header className="drawer-header">
          <div className="drawer-title">
            <Icon size={17} />
            <div>
              <h3>{citation.title}</h3>
              {citation.section_title ? <p>{citation.section_title}</p> : null}
            </div>
          </div>
          <button title="Close" onClick={onClose} className="drawer-close">
            <X size={16} />
          </button>
        </header>

        <dl className="drawer-meta">
          <div>
            <dt>Source path</dt>
            <dd>{citation.source_path}</dd>
          </div>
          {citation.page_number ? (
            <div>
              <dt>Page</dt>
              <dd>{citation.page_number}</dd>
            </div>
          ) : null}
          {citation.topic ? (
            <div>
              <dt>Topic</dt>
              <dd>
                <span className={`topic-pill topic-${citation.topic}`}>{citation.topic}</span>
              </dd>
            </div>
          ) : null}
          <div>
            <dt>Relevance score</dt>
            <dd>{citation.score.toFixed(3)}</dd>
          </div>
        </dl>

        <section className="drawer-snippet">
          <p>{citation.snippet}</p>
        </section>

        {citation.source_type !== "live" ? (
          <footer className="drawer-footer">
            <span>
              <ExternalLink size={13} />
              {citation.source_path}
              {citation.page_number ? ` · page ${citation.page_number}` : ""}
            </span>
          </footer>
        ) : null}
      </aside>
    </div>
  );
}
