import React, { useState } from "react";
import type { Match } from "../types";
import { api } from "../api";

interface Props {
  match: Match;
  onStatusChanged: (updated: Match) => void;
  onPreviewEmail: (match: Match) => void;
  onSendEmail: (match: Match) => void;
  onViewRedline: (match: Match) => void;
  currentDocTitle?: string;
  onSelectDocument?: (docTitle: string, clauseId?: number) => void;
}

export const MatchCard: React.FC<Props> = ({
  match,
  onStatusChanged,
  onPreviewEmail,
  onSendEmail,
  onViewRedline,
  currentDocTitle,
  onSelectDocument,
}) => {
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [loadingRedline, setLoadingRedline] = useState(false);
  const [loadingStatus, setLoadingStatus] = useState(false);

  const handleReadAloud = async () => {
    if (isSpeaking) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
      return;
    }

    try {
      const { text } = await api.speech(match.id);
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 0.95;
      utterance.lang = "en-SG"; // fallback to en browser default

      utterance.onend = () => setIsSpeaking(false);
      utterance.onerror = () => setIsSpeaking(false);

      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(utterance);
      setIsSpeaking(true);
    } catch (err) {
      console.error("Speech synthesis failed", err);
      setIsSpeaking(false);
    }
  };

  const handleDraftRedline = async () => {
    if (match.proposed_redline) {
      onViewRedline(match);
      return;
    }
    setLoadingRedline(true);
    try {
      const updated = await api.redline(match.id);
      onStatusChanged(updated);
      onViewRedline(updated);
    } catch (err) {
      console.error("Redline failed", err);
    } finally {
      setLoadingRedline(false);
    }
  };

  const handleUpdateStatus = async (status: string) => {
    setLoadingStatus(true);
    try {
      const updated = await api.setStatus(match.id, status);
      onStatusChanged(updated);
    } catch (err) {
      console.error("Status update failed", err);
    } finally {
      setLoadingStatus(false);
    }
  };

  const getVerdictBadge = () => {
    if (match.material === true) {
      if (match.severity === "high") {
        return <span className="alert-verdict-pill pill-high">🚨 Material Impact (High)</span>;
      }
      return <span className="alert-verdict-pill pill-medium">⚠ Material Impact (Med)</span>;
    }
    if (match.material === null) {
      return <span className="alert-verdict-pill pill-uncertain">🔍 Needs Review (Uncertain)</span>;
    }
    return <span className="alert-verdict-pill pill-none">✓ Not Material</span>;
  };

  // Demo changes are written for the demo, so their wording must never be presented as the gazette's.
  const illustrative = match.change?.source === "fixture";

  const cardSeverityClass =
    match.material === true
      ? match.severity === "high"
        ? "severity-high"
        : "severity-medium"
      : match.material === null
      ? "severity-uncertain"
      : "severity-none";

  return (
    <div className={`alert-card ${cardSeverityClass}`}>
      <div className="alert-top">
        {getVerdictBadge()}
        <span style={{ fontSize: "0.74rem", color: "var(--text-muted)", textTransform: "capitalize" }}>
          Status: <strong>{match.status}</strong>
        </span>
      </div>

      <div className="alert-clause-target" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "6px" }}>
        {match.clause ? (
          <span>
            <strong>{match.clause.document_title}</strong> — Clause {match.clause.clause_ref}: {match.clause.heading}
          </span>
        ) : (
          <span>Clause ID #{match.clause_id}</span>
        )}

        {onSelectDocument && match.clause?.document_title && match.clause.document_title !== currentDocTitle && (
          <button
            type="button"
            className="btn-switch-template"
            onClick={() => onSelectDocument(match.clause!.document_title, match.clause?.id)}
            title={`Switch Precedent Library view to ${match.clause.document_title}`}
          >
            Switch to Template →
          </button>
        )}
      </div>

      <div className="alert-reliance-source">
        <span>Relies on: </span>
        <strong>
          {match.label?.display ||
            `${match.label?.instrument || ""} ${match.label?.provision || ""}`}
        </strong>
      </div>

      <div className="alert-reasoning">
        {match.reasoning}
      </div>

      {match.changed_excerpt && (
        <div className="alert-grounding-quote">
          <div style={{ fontSize: "0.7rem", fontWeight: 700, textTransform: "uppercase", color: "#6c757d", marginBottom: "2px" }}>
            {illustrative ? "The change says (illustrative wording):" : "The change says:"}
          </div>
          "{match.changed_excerpt}"
        </div>
      )}

      {match.suggested_action && (
        <div style={{ fontSize: "0.78rem", color: "#2b4365" }}>
          <strong>Suggested Action:</strong> {match.suggested_action}
        </div>
      )}

      {match.owner && (
        <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
          Responsible Lawyer: <strong>{match.owner.name}</strong> ({match.owner.email})
        </div>
      )}

      <div className="alert-actions-row">
        <button
          onClick={() => onSendEmail(match)}
          className="btn-primary"
          style={{ fontSize: "0.75rem", padding: "4px 8px" }}
        >
          ✉ Email Owner
        </button>

        <button
          onClick={() => onPreviewEmail(match)}
          style={{ fontSize: "0.75rem", padding: "4px 8px" }}
        >
          Preview Email
        </button>

        <button
          onClick={handleReadAloud}
          style={{
            fontSize: "0.75rem",
            padding: "4px 8px",
            background: isSpeaking ? "#fee2e2" : undefined,
            color: isSpeaking ? "#c0392b" : undefined,
          }}
        >
          {isSpeaking ? "⏹ Stop Audio" : "🔊 Read Aloud (TTS)"}
        </button>

        <button
          onClick={handleDraftRedline}
          disabled={loadingRedline}
          style={{ fontSize: "0.75rem", padding: "4px 8px" }}
        >
          {loadingRedline
            ? "Drafting..."
            : match.proposed_redline
            ? "View Redline"
            : "Draft Redline"}
        </button>

        <div style={{ marginLeft: "auto", display: "flex", gap: "6px" }}>
          {match.status !== "applied" && (
            <button
              onClick={() => handleUpdateStatus("applied")}
              disabled={loadingStatus}
              style={{ fontSize: "0.72rem", padding: "4px 8px", color: "#166534" }}
              title="Record that a lawyer approved this alert. Keystone never edits a template itself."
            >
              ✓ Approve
            </button>
          )}
          {match.status !== "dismissed" && (
            <button
              onClick={() => handleUpdateStatus("dismissed")}
              disabled={loadingStatus}
              style={{ fontSize: "0.72rem", padding: "4px 8px", color: "#6c757d" }}
              title="Dismiss Alert"
            >
              Dismiss
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
