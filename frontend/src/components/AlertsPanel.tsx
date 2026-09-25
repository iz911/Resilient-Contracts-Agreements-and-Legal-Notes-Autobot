import React, { useState, useRef, useEffect } from "react";
import type { Match } from "../types";
import { MatchCard } from "./MatchCard";

interface Props {
  matches: Match[];
  onStatusChanged: (updated: Match) => void;
  onPreviewEmail: (match: Match) => void;
  onSendEmail: (match: Match) => void;
  onViewRedline: (match: Match) => void;
  isHighlighted?: boolean;
  onClearHighlight?: () => void;
  currentDocTitle?: string;
  onSelectDocument?: (docTitle: string, clauseId?: number) => void;
  isSteppedMode?: boolean;
  onBackToRadar?: () => void;
}

export const AlertsPanel: React.FC<Props> = ({
  matches,
  onStatusChanged,
  onPreviewEmail,
  onSendEmail,
  onViewRedline,
  isHighlighted = false,
  onClearHighlight,
  currentDocTitle,
  onSelectDocument,
  isSteppedMode = false,
  onBackToRadar,
}) => {
  const [showNonMaterial, setShowNonMaterial] = useState(false);
  const panelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (isHighlighted && panelRef.current) {
      panelRef.current.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [isHighlighted]);

  // Group and sort matches:
  // 1. material === true (high first, then medium, then low)
  // 2. material === null (uncertain / needs review)
  // 3. material === false (not material)
  const severityScore = (m: Match) => {
    if (m.material === true) {
      if (m.severity === "high") return 100;
      if (m.severity === "medium") return 80;
      return 60;
    }
    if (m.material === null) return 40;
    return 10;
  };

  const sortedMatches = [...matches].sort((a, b) => severityScore(b) - severityScore(a));

  const activeAlerts = sortedMatches.filter((m) => m.material !== false);
  const nonMaterial = sortedMatches.filter((m) => m.material === false);

  if (matches.length === 0) {
    return (
      <div
        id="alerts-deck-panel"
        ref={panelRef}
        className={`pane-card alerts-panel-card ${isHighlighted ? "alerts-deck-highlighted" : ""}`}
      >
        <div className="pane-header">
          <div className="pane-title" style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
            <span className="tool-badge-pill tool-pill-amber">Tool ③</span>
            <span>Impact & Redline Deck</span>
            <span className="tool-subtitle-tag">0 Actionable Alerts</span>
          </div>
          {isHighlighted && (
            <span className="focus-badge-pulse">🎯 FOCUS: ALERTS DECK</span>
          )}
        </div>
        {isHighlighted && (
          <div className="alerts-deck-focus-banner">
            <div className="focus-banner-left">
              <span className="focus-badge">🎯 FOCUS</span>
              <div className="focus-text">
                <strong>Regulatory Alerts Deck Focused:</strong> Awaiting scan results.
              </div>
            </div>
            {onClearHighlight && (
              <button
                type="button"
                className="focus-dismiss-btn"
                onClick={onClearHighlight}
                title="Dismiss highlight"
              >
                ✕ Dismiss Highlight
              </button>
            )}
          </div>
        )}
        <div style={{ padding: "30px", textAlign: "center", color: "var(--text-muted)", fontSize: "0.85rem" }}>
          No active scan or alerts. Select a regulatory change in Tool ② and click <strong>Scan</strong> to analyze impact across templates.
        </div>
        {isSteppedMode && onBackToRadar && (
          <div className="stepped-nav-footer" style={{ padding: "16px", borderTop: "1px solid var(--border-color)" }}>
            <button
              type="button"
              className="btn-stepped-prev"
              onClick={onBackToRadar}
            >
              ← Back to Tool ②: Regulatory Radar
            </button>
          </div>
        )}
      </div>
    );
  }

  return (
    <div
      id="alerts-deck-panel"
      ref={panelRef}
      className={`pane-card alerts-panel-card ${isHighlighted ? "alerts-deck-highlighted" : ""}`}
    >
      <div className="pane-header">
        <div className="pane-title" style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
          <span className="tool-badge-pill tool-pill-amber">Tool ③</span>
          <span>Impact & Redline Deck</span>
          <span className="tool-subtitle-tag">({activeAlerts.length} Actionable)</span>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          {isHighlighted && (
            <span className="focus-badge-pulse">🎯 FOCUS: ALERTS DECK</span>
          )}
          <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
            Human-in-the-loop review required
          </span>
        </div>
      </div>

      {isHighlighted && (
        <div className="alerts-deck-focus-banner">
          <div className="focus-banner-left">
            <span className="focus-badge">🎯 FOCUS</span>
            <div className="focus-text">
              <strong>Reviewing Impact Triage Deck:</strong>{" "}
              {activeAlerts.length} actionable alert(s) detected. Read the quoted wording of the change, review any redlines, and notify partners below.
            </div>
          </div>
          {onClearHighlight && (
            <button
              type="button"
              className="focus-dismiss-btn"
              onClick={onClearHighlight}
              title="Dismiss highlight"
            >
              ✕ Dismiss Highlight
            </button>
          )}
        </div>
      )}

      <div style={{ padding: "16px", display: "flex", flexDirection: "column", gap: "12px" }}>
        {/* Template Scope Banner: Clarifies whether the active template is affected */}
        {currentDocTitle && matches.length > 0 && (
          <div
            className={`template-scan-summary-banner ${
              activeAlerts.some((m) => m.clause?.document_title === currentDocTitle)
                ? "affected"
                : "unaffected"
            }`}
          >
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: "6px" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                {activeAlerts.some((m) => m.clause?.document_title === currentDocTitle) ? (
                  <>
                    <span className="badge-affected-pulse">⚠ Impact Detected</span>
                    <span style={{ fontSize: "0.82rem", color: "#991b1b" }}>
                      Active template "<strong>{currentDocTitle}</strong>" has affected clauses.
                    </span>
                  </>
                ) : (
                  <>
                    <span className="badge-clear">✓ Unaffected</span>
                    <span style={{ fontSize: "0.82rem", color: "#1e3a8a" }}>
                      Active template "<strong>{currentDocTitle}</strong>" is not affected by this change.
                    </span>
                  </>
                )}
              </div>
              {!activeAlerts.some((m) => m.clause?.document_title === currentDocTitle) && activeAlerts.length > 0 && (
                <span style={{ fontSize: "0.74rem", color: "#64748b" }}>
                  ({activeAlerts.length} alert{activeAlerts.length > 1 ? "s" : ""} in other templates below)
                </span>
              )}
            </div>
          </div>
        )}

        <div className="alerts-deck">
          {activeAlerts.length === 0 ? (
            <div style={{ background: "#f8f9fa", padding: "14px", borderRadius: "4px", textAlign: "center", fontSize: "0.84rem", color: "var(--text-muted)" }}>
              ✓ No material impact found for this change.
            </div>
          ) : (
            activeAlerts.map((match) => (
              <MatchCard
                key={match.id}
                match={match}
                onStatusChanged={onStatusChanged}
                onPreviewEmail={onPreviewEmail}
                onSendEmail={onSendEmail}
                onViewRedline={onViewRedline}
                currentDocTitle={currentDocTitle}
                onSelectDocument={onSelectDocument}
              />
            ))
          )}
        </div>

        {nonMaterial.length > 0 && (
          <div style={{ borderTop: "1px solid var(--border-color)", paddingTop: "10px" }}>
            <button
              onClick={() => setShowNonMaterial(!showNonMaterial)}
              style={{ fontSize: "0.76rem", width: "100%", padding: "6px" }}
            >
              {showNonMaterial
                ? `Hide ${nonMaterial.length} Non-Material Collisions ▲`
                : `Show ${nonMaterial.length} Non-Material Collisions (Shared Topics/Acts) ▼`}
            </button>

            {showNonMaterial && (
              <div style={{ marginTop: "10px", display: "flex", flexDirection: "column", gap: "10px" }}>
                {nonMaterial.map((match) => (
                  <MatchCard
                    key={match.id}
                    match={match}
                    onStatusChanged={onStatusChanged}
                    onPreviewEmail={onPreviewEmail}
                    onSendEmail={onSendEmail}
                    onViewRedline={onViewRedline}
                    currentDocTitle={currentDocTitle}
                    onSelectDocument={onSelectDocument}
                  />
                ))}
              </div>
            )}
          </div>
        )}

        {isSteppedMode && onBackToRadar && (
          <div className="stepped-nav-footer" style={{ marginTop: "20px" }}>
            <button
              type="button"
              className="btn-stepped-prev"
              onClick={onBackToRadar}
            >
              ← Back to Tool ②: Regulatory Radar
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
