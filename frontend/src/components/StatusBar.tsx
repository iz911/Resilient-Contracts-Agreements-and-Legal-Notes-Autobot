import React from "react";
import type { Status } from "../types";

interface Props {
  status: Status | null;
  loading: boolean;
  onRefresh: () => void;
}

export const StatusBar: React.FC<Props> = ({ status, loading, onRefresh }) => {
  if (!status) {
    return (
      <div className="status-bar">
        <span>{loading ? "Connecting to backend..." : "Backend offline"}</span>
      </div>
    );
  }

  const t1 = status.llm?.tool1?.enabled;
  const t3 = status.llm?.tool3?.enabled;

  return (
    <div className="status-bar">
      <div className="status-metric">
        <span>Corpus:</span>
        <strong>{status.counts.documents} docs</strong>
        <span>·</span>
        <strong>{status.counts.clauses} clauses</strong>
        <span>·</span>
        <strong>{status.counts.labels} labels</strong>
      </div>
      <span>|</span>
      <div className="status-metric">
        <span>Engine:</span>
        <span className={t1 || t3 ? "status-badge badge-green" : "status-badge badge-neutral"}>
          {t1 || t3 ? "LLM Active" : "Deterministic Fallback (Regex + Diff)"}
        </span>
      </div>
      <span>|</span>
      <div className="status-metric">
        <span>Email Mode:</span>
        <span className="status-badge badge-neutral">{status.email_mode}</span>
      </div>
      <button
        onClick={onRefresh}
        title="Refresh Status"
        style={{ padding: "2px 8px", fontSize: "0.75rem" }}
      >
        ↻
      </button>
    </div>
  );
};
