import { Download, FileText } from "lucide-react";

import type { EmissionsReport } from "../lib/types";
import { reportCsvUrl } from "../lib/api";

export function ReportPanel({ report }: { report: EmissionsReport }) {
  return (
    <section className="panel report-panel">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">ESG export</p>
          <h2>Emissions summary</h2>
        </div>
        <FileText size={19} />
      </div>
      <p className="report-copy">{report.narrative}</p>
      <div className="report-grid">
        <span>
          CH4 estimated <strong>{report.methane_kg_estimated.toLocaleString()} kg</strong>
        </span>
        <span>
          CO2e impact <strong>{report.co2e_tonnes_20yr.toLocaleString()} t</strong>
        </span>
        <span>
          Gas value <strong>${Math.round(report.gas_value_usd).toLocaleString()}</strong>
        </span>
        <span>
          Avoided penalty <strong>${Math.round(report.avoided_penalty_usd).toLocaleString()}</strong>
        </span>
      </div>
      <a className="download-button" href={reportCsvUrl("daily")} title="Download daily emissions CSV">
        <Download size={16} />
        Export CSV
      </a>
    </section>
  );
}
