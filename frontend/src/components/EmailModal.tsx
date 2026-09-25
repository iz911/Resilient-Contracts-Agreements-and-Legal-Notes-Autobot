import React from "react";
import type { EmailPreview, Match, NotifyResult } from "../types";

interface Props {
  match: Match;
  previewData?: EmailPreview | null;
  notifyResult?: NotifyResult | null;
  onClose: () => void;
  onSend?: () => void;
  loading?: boolean;
}

export const EmailModal: React.FC<Props> = ({
  match,
  previewData,
  notifyResult,
  onClose,
  onSend,
  loading = false,
}) => {
  const isSent = Boolean(notifyResult);
  const to = notifyResult?.result?.to || previewData?.to || match.owner?.email || "owner@example.com";
  const subject = notifyResult?.result?.subject || previewData?.subject || `[Keystone Alert] Action Required: ${match.clause?.document_title}`;
  const bodyText = notifyResult?.result?.body_text || previewData?.body_text || "";

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div className="modal-title">
            {isSent ? "✓ Notification Sent to Clause Owner" : "✉ Preview Partner Notification Email"}
          </div>
          <button onClick={onClose} style={{ border: "none", fontSize: "1.1rem" }}>
            ✕
          </button>
        </div>

        <div className="modal-body">
          {isSent && (
            <div style={{ background: "#d4edda", color: "#155724", padding: "10px 14px", borderRadius: "4px", fontSize: "0.82rem" }}>
              <strong>Sent via {notifyResult?.result?.mode} mode.</strong> In production this dispatches to the template's designated partner.
            </div>
          )}

          <div className="email-preview-box">
            <div className="email-headers">
              <div className="email-header-line">
                <span className="email-header-label">To:</span>
                <strong>{to}</strong>
                {match.owner && <span>({match.owner.name} — {match.owner.role})</span>}
              </div>
              <div className="email-header-line">
                <span className="email-header-label">Subject:</span>
                <strong>{subject}</strong>
              </div>
              <div className="email-header-line">
                <span className="email-header-label">Trigger:</span>
                <span>{match.label?.display || "Statutory Change"}</span>
              </div>
            </div>

            <div style={{ whiteSpace: "pre-wrap", fontFamily: "var(--font-sans)", fontSize: "0.84rem", color: "#2b303a" }}>
              {bodyText || "Loading notification text..."}
            </div>
          </div>
        </div>

        <div className="modal-footer">
          <button onClick={onClose}>Close</button>
          {!isSent && onSend && (
            <button onClick={onSend} disabled={loading} className="btn-primary">
              {loading ? "Sending..." : "Send Email to Owner Now"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
