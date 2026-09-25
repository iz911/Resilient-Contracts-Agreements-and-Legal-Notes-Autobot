import React from "react";
import type { Match } from "../types";

interface Props {
  match: Match;
  onClose: () => void;
  onApply: (matchId: number) => void;
  onDismiss: (matchId: number) => void;
}

/* The clause as it stands, set against the proposed redline. Approving records the decision only: Keystone
   never edits a template itself. Without an AI model Keystone drafts no wording, and says so instead of
   offering to approve a redline that doesn't exist. */
export const RedlineModal: React.FC<Props> = ({
  match,
  onClose,
  onApply,
  onDismiss,
}) => {
  const currentText = match.clause?.text || "";
  const proposedText = match.proposed_redline || "";
  const illustrative = match.change?.source === "fixture";

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-card" style={{ maxWidth: "720px" }} onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <div className="modal-title">
              {proposedText ? "Proposed Redline" : "Redline"} — Clause {match.clause?.clause_ref} ({match.clause?.heading})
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
          {proposedText ? (
            <div style={{ background: "#fff8e6", border: "1px solid #ffeeba", color: "#856404", padding: "10px 14px", borderRadius: "4px", fontSize: "0.82rem" }}>
              <strong>For a lawyer to decide:</strong> Approving records the decision. Keystone never edits a template itself.
            </div>
          ) : (
            <div style={{ background: "#f8f9fa", border: "1px solid #d8dde6", color: "#383f4a", padding: "10px 14px", borderRadius: "4px", fontSize: "0.82rem" }}>
              <strong>No wording drafted:</strong> Keystone drafts new wording only with an AI model, and none is
              configured. It won't invent wording without one. Draft the change by hand from the clause and the quoted
              change below, or configure a model for Tool 3 in <code>.env</code>.
            </div>
          )}

          <div>
            <div className="field-label" style={{ marginBottom: "6px" }}>Current Clause in Template:</div>
            <div
              style={{
                background: proposedText ? "#fdf2f2" : "#f8f9fa",
                border: `1px solid ${proposedText ? "#f8d7da" : "#d8dde6"}`,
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

          {proposedText && (
            <div>
              <div className="field-label" style={{ marginBottom: "6px" }}>Proposed Wording:</div>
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
          )}

          {match.changed_excerpt && (
            <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", background: "#f8f9fa", padding: "8px", borderRadius: "4px" }}>
              <strong>{illustrative ? "The change says (illustrative wording):" : "The change says:"}</strong> "{match.changed_excerpt}"
            </div>
          )}
        </div>

        <div className="modal-footer">
          {proposedText ? (
            <>
              <button onClick={onClose}>Cancel</button>
              <button
                onClick={() => {
                  onDismiss(match.id);
                  onClose();
                }}
                className="btn-danger"
              >
                Reject
              </button>
              <button
                onClick={() => {
                  onApply(match.id);
                  onClose();
                }}
                className="btn-primary"
              >
                Approve the redline
              </button>
            </>
          ) : (
            <button onClick={onClose}>Close</button>
          )}
        </div>
      </div>
    </div>
  );
};
