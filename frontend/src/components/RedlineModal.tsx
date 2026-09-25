import React from "react";
import type { Match } from "../types";

interface Props {
  match: Match;
  onClose: () => void;
  onApply: (matchId: number) => void;
  onDismiss: (matchId: number) => void;
}

export const RedlineModal: React.FC<Props> = ({
  match,
  onClose,
  onApply,
  onDismiss,
}) => {
  const currentText = match.clause?.text || "";
  const proposedText = match.proposed_redline || currentText;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-card" style={{ maxWidth: "720px" }} onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <div className="modal-title">
              Proposed Redline — Clause {match.clause?.clause_ref} ({match.clause?.heading})
            </div>
            <div style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
              {match.clause?.document_title}
            </div>
          </div>
          <button onClick={onClose} style={{ border: "none", fontSize: "1.1rem" }}>
            ✕
          </button>
        </div>

        <div className="modal-body">
          <div style={{ background: "#fff8e6", border: "1px solid #ffeeba", color: "#856404", padding: "10px 14px", borderRadius: "4px", fontSize: "0.82rem" }}>
            <strong>Human-in-the-Loop Safe:</strong> Keystone generates redline diffs for partner review. Proposed amendments are <em>never</em> auto-applied to firm templates.
          </div>

          <div>
            <div className="field-label" style={{ marginBottom: "6px" }}>Current Clause in Template:</div>
            <div
              style={{
                background: "#fdf2f2",
                border: "1px solid #f8d7da",
                borderRadius: "4px",
                padding: "12px",
                fontFamily: "var(--font-serif)",
                fontSize: "0.88rem",
                lineHeight: "1.5",
              }}
            >
              {currentText}
            </div>
          </div>

          <div>
            <div className="field-label" style={{ marginBottom: "6px" }}>Proposed Redline / Updated Text:</div>
            <div
              style={{
                background: "#f0fdf4",
                border: "1px solid #bbf7d0",
                borderRadius: "4px",
                padding: "12px",
                fontFamily: "var(--font-serif)",
                fontSize: "0.88rem",
                lineHeight: "1.5",
                color: "#14532d",
              }}
            >
              {proposedText}
            </div>
          </div>

          {match.changed_excerpt && (
            <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", background: "#f8f9fa", padding: "8px", borderRadius: "4px" }}>
              <strong>Grounding Trigger:</strong> "{match.changed_excerpt}"
            </div>
          )}
        </div>

        <div className="modal-footer">
          <button onClick={onClose}>Cancel</button>
          <button
            onClick={() => {
              onDismiss(match.id);
              onClose();
            }}
            className="btn-danger"
          >
            Reject / Dismiss
          </button>
          <button
            onClick={() => {
              onApply(match.id);
              onClose();
            }}
            className="btn-primary"
          >
            ✓ Approve & Apply to Template
          </button>
        </div>
      </div>
    </div>
  );
};
