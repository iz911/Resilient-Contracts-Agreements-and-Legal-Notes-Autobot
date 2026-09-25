import React from "react";
import type { AssistantDirective, WorkflowStep } from "../types";

interface Props {
  assistantDirective: AssistantDirective | null;
  onClearDirective: () => void;
  currentStep: WorkflowStep;
  onNavigateStep: (step: WorkflowStep) => void;
  documentTitle: string;
  unconfirmedLabelsCount: number;
  firstUnconfirmedClauseId?: number;
  hasScanRun: boolean;
  materialAlertsCount: number;
  totalMatchesCount: number;
  onFocusClause?: (clauseId: number) => void;
  onTriggerScan?: () => void;
}

export const NextBestActionBanner: React.FC<Props> = ({
  assistantDirective,
  onClearDirective,
  currentStep,
  onNavigateStep,
  documentTitle,
  unconfirmedLabelsCount,
  firstUnconfirmedClauseId,
  hasScanRun,
  materialAlertsCount,
  totalMatchesCount,
  onFocusClause,
  onTriggerScan,
}) => {
  // 1. Assistant Directive has top priority when active
  if (assistantDirective) {
    return (
      <div className="nba-hero-card nba-directive">
        <div className="nba-left">
          <div className="nba-badge-row">
            <span className="nba-pill nba-pill-directive">💬 ASSISTANT DIRECTIVE</span>
            <span className="nba-step-indicator">
              Stage {assistantDirective.step} of 3
            </span>
          </div>
          <div className="nba-message">
            <strong>Assistant Mission:</strong> {assistantDirective.message}
          </div>
        </div>

        <div className="nba-actions">
          {assistantDirective.targetClauseId && onFocusClause ? (
            <button
              type="button"
              className="nba-btn-primary"
              onClick={() => {
                onNavigateStep(assistantDirective.step);
                onFocusClause(assistantDirective.targetClauseId!);
              }}
            >
              🎯 Focus Target Clause
            </button>
          ) : (
            <button
              type="button"
              className="nba-btn-primary"
              onClick={() => onNavigateStep(assistantDirective.step)}
            >
              👉 Continue to Stage {assistantDirective.step}
            </button>
          )}

          <button
            type="button"
            className="nba-btn-ghost"
            onClick={onClearDirective}
            title="Dismiss assistant directive"
          >
            ✕ Dismiss
          </button>
        </div>
      </div>
    );
  }

  // 2. Active Scan with Material Conflicts
  if (hasScanRun && materialAlertsCount > 0) {
    return (
      <div className="nba-hero-card nba-danger">
        <div className="nba-left">
          <div className="nba-badge-row">
            <span className="nba-pill nba-pill-danger">🚨 STAGE ③ ACTION REQUIRED</span>
            <span className="nba-step-indicator">Critical Impact Detected</span>
          </div>
          <div className="nba-message">
            <strong>Regulatory Collision:</strong> {materialAlertsCount} clause
            {materialAlertsCount > 1 ? "s" : ""} in "<em>{documentTitle}</em>"{" "}
            directly conflict with the amended law. Review the quoted wording of the change and any proposed redlines.
          </div>
        </div>

        <div className="nba-actions">
          <button
            type="button"
            className="nba-btn-primary pulse-btn"
            onClick={() => onNavigateStep(3)}
          >
            👉 Review Proposed Redlines & Quotes →
          </button>
        </div>
      </div>
    );
  }

  // 3. Unconfirmed Statutory Anchors on Active Contract
  if (unconfirmedLabelsCount > 0) {
    return (
      <div className="nba-hero-card nba-warning">
        <div className="nba-left">
          <div className="nba-badge-row">
            <span className="nba-pill nba-pill-warning">⚠ STAGE ① ACTION REQUIRED</span>
            <span className="nba-step-indicator">Human-in-the-Loop Verification</span>
          </div>
          <div className="nba-message">
            "<em>{documentTitle}</em>" has <strong>{unconfirmedLabelsCount} unconfirmed</strong> statutory
            dependency{unconfirmedLabelsCount > 1 ? "ies" : ""}. Verify anchors to protect this template against regulatory drift.
          </div>
        </div>

        <div className="nba-actions">
          {firstUnconfirmedClauseId && onFocusClause ? (
            <button
              type="button"
              className="nba-btn-primary"
              onClick={() => {
                onNavigateStep(1);
                onFocusClause(firstUnconfirmedClauseId);
              }}
            >
              ✓ Verify Next Citation Anchor
            </button>
          ) : (
            <button
              type="button"
              className="nba-btn-primary"
              onClick={() => onNavigateStep(1)}
            >
              ✓ Review Anchors in Precedents
            </button>
          )}

          <button
            type="button"
            className="nba-btn-ghost"
            onClick={() => onNavigateStep(2)}
            title="Skip to Regulatory Radar"
          >
            Skip to Radar →
          </button>
        </div>
      </div>
    );
  }

  // 4. Anchors Verified & Ready to Scan
  if (!hasScanRun) {
    return (
      <div className="nba-hero-card nba-ready">
        <div className="nba-left">
          <div className="nba-badge-row">
            <span className="nba-pill nba-pill-ready">⚡ STAGE ② READY</span>
            <span className="nba-step-indicator">Precedents Locked</span>
          </div>
          <div className="nba-message">
            All clauses in "<em>{documentTitle}</em>" are anchored. Test how upcoming Singapore gazettes, circulars, or court rulings affect this template.
          </div>
        </div>

        <div className="nba-actions">
          <button
            type="button"
            className="nba-btn-primary"
            onClick={() => {
              onNavigateStep(2);
              if (onTriggerScan) {
                // Focus radar
              }
            }}
          >
            ⚡ Advance to Radar & Ingest Change →
          </button>
        </div>
      </div>
    );
  }

  // 5. Clean Scan (0 Conflicts)
  return (
    <div className="nba-hero-card nba-success">
      <div className="nba-left">
        <div className="nba-badge-row">
          <span className="nba-pill nba-pill-success">✓ TEMPLATE RESILIENT</span>
          <span className="nba-step-indicator">Audit Complete</span>
        </div>
        <div className="nba-message">
          Zero direct conflicts detected in "<em>{documentTitle}</em>".
          {totalMatchesCount > 0
            ? ` (${totalMatchesCount} related non-material provisions noted).`
            : " The legal foundation remains intact."}
        </div>
      </div>

      <div className="nba-actions">
        <button
          type="button"
          className="nba-btn-secondary"
          onClick={() => onNavigateStep(2)}
        >
          🔄 Test Another Regulatory Change
        </button>
      </div>
    </div>
  );
};
