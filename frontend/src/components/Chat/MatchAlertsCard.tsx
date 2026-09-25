import React from "react";
import type { MatchAlertsWidget } from "../../types";

interface MatchAlertsCardProps {
  widget: MatchAlertsWidget;
  onOpenWorkbench: (widget: MatchAlertsWidget) => void;
}

export const MatchAlertsCard: React.FC<MatchAlertsCardProps> = ({
  widget,
  onOpenWorkbench,
}) => {
  return (
    <div className="match-alerts-card">
      <div className="match-alerts-header">
        <span className="match-alerts-icon">⚡</span>
        <div className="match-alerts-title-box">
          <div className="match-alerts-title">Impact Triage Findings</div>
          <div className="match-alerts-subtitle">{widget.change_title}</div>
        </div>
        <div className="match-alerts-stats">
          <span className="badge-stat material">{widget.material_count} Material</span>
          <span className="badge-stat total">{widget.total_matches} Total Matches</span>
        </div>
      </div>

      <div className="match-alerts-list">
        {widget.alerts.map((alert) => (
          <div key={alert.id} className={`match-alert-item sev-${alert.severity}`}>
            <div className="alert-item-header">
              <div className="alert-clause-info">
                <strong>{alert.document_title}</strong> — Clause {alert.clause_ref}
              </div>
              <span className={`severity-tag sev-${alert.severity}`}>
                {alert.severity.toUpperCase()}
              </span>
            </div>

            {alert.changed_excerpt && (
              <div className="alert-grounding-quote">
                <span className="quote-label">
                  {widget.illustrative ? "The change says (illustrative wording):" : "The change says:"}
                </span>
                <blockquote>"{alert.changed_excerpt}"</blockquote>
              </div>
            )}

            {alert.reasoning && (
              <p className="alert-reasoning-text">{alert.reasoning}</p>
            )}
          </div>
        ))}
      </div>

      <div className="match-alerts-footer">
        <button
          type="button"
          className="btn-secondary"
          onClick={() => onOpenWorkbench(widget)}
          style={{ fontSize: "0.82rem", padding: "6px 14px", display: "inline-flex", alignItems: "center", gap: "6px" }}
        >
          <span>Open Alerts Deck in Workbench</span>
          <span>→</span>
        </button>
      </div>
    </div>
  );
};
