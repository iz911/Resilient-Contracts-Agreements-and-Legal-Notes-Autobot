import React from "react";
import type { WorkbenchViewMode, WorkflowStep } from "../types";

interface Props {
  currentStep: WorkflowStep;
  onSelectStep: (step: WorkflowStep) => void;
  viewMode: WorkbenchViewMode;
  onChangeViewMode: (mode: WorkbenchViewMode) => void;
  documentTitle?: string;
  verifiedCount: number;
  unconfirmedCount: number;
  totalClausesCount: number;
  activeFixtureTitle?: string;
  hasScanRun: boolean;
  materialAlertsCount: number;
  totalMatchesCount: number;
}

export const WorkbenchStepper: React.FC<Props> = ({
  currentStep,
  onSelectStep,
  viewMode,
  onChangeViewMode,
  documentTitle,
  verifiedCount,
  unconfirmedCount,
  totalClausesCount,
  activeFixtureTitle,
  hasScanRun,
  materialAlertsCount,
  totalMatchesCount,
}) => {
  return (
    <div className="workbench-stepper-container">
      <div className="workbench-stepper-header">
        <div className="stepper-mode-pill-group">
          <span className="stepper-mode-label">Workbench Layout:</span>
          <button
            type="button"
            className={`stepper-mode-btn ${viewMode === "stepped" ? "active" : ""}`}
            onClick={() => onChangeViewMode("stepped")}
            title="Focus on one step at a time with guided progression"
          >
            🧭 Stepped Flow
          </button>
          <button
            type="button"
            className={`stepper-mode-btn ${viewMode === "studio" ? "active" : ""}`}
            onClick={() => onChangeViewMode("studio")}
            title="Show Precedents, Radar, and Alerts Deck side-by-side"
          >
            🎛️ Studio Grid
          </button>
        </div>

        <div className="stepper-pipeline-title">
          <span>Legal Resilience Pipeline</span>
          <span className="stepper-pipeline-hint">
            {viewMode === "stepped"
              ? "Step-by-step workflow"
              : "Click any stage to jump & spotlight"}
          </span>
        </div>
      </div>

      <div className="workbench-stepper-track">
        {/* Step 1: Precedent Shield */}
        <div
          className={`stepper-step-card ${currentStep === 1 ? "active" : ""} ${
            totalClausesCount > 0 && unconfirmedCount === 0 ? "completed" : ""
          }`}
          onClick={() => onSelectStep(1)}
          role="button"
          tabIndex={0}
        >
          <div className="step-card-num">1</div>
          <div className="step-card-content">
            <div className="step-card-title">
              <span className="step-badge tool-badge-1">Tool ①</span>
              <span>Precedent Shield</span>
            </div>
            <div className="step-card-desc">
              {documentTitle ? documentTitle : "Select Precedent"}
            </div>
            <div className="step-card-status">
              {totalClausesCount === 0 ? (
                <span className="status-pill status-neutral">No clauses</span>
              ) : unconfirmedCount > 0 ? (
                <span className="status-pill status-warning">
                  ⚠ {unconfirmedCount} Unconfirmed
                </span>
              ) : (
                <span className="status-pill status-success">
                  ✓ {verifiedCount} Verified
                </span>
              )}
            </div>
          </div>
        </div>

        <div className="stepper-connector">➔</div>

        {/* Step 2: Regulatory Radar */}
        <div
          className={`stepper-step-card ${currentStep === 2 ? "active" : ""} ${
            hasScanRun ? "completed" : ""
          }`}
          onClick={() => onSelectStep(2)}
          role="button"
          tabIndex={0}
        >
          <div className="step-card-num">2</div>
          <div className="step-card-content">
            <div className="step-card-title">
              <span className="step-badge tool-badge-2">Tool ②</span>
              <span>Regulatory Radar</span>
            </div>
            <div className="step-card-desc" title={activeFixtureTitle || "Regulatory Ingestion"}>
              {activeFixtureTitle
                ? activeFixtureTitle.length > 28
                  ? `${activeFixtureTitle.slice(0, 26)}…`
                  : activeFixtureTitle
                : "Select Gazette / Ruling"}
            </div>
            <div className="step-card-status">
              {hasScanRun ? (
                <span className="status-pill status-success">✓ Scanned</span>
              ) : (
                <span className="status-pill status-info">● Ready to Scan</span>
              )}
            </div>
          </div>
        </div>

        <div className="stepper-connector">➔</div>

        {/* Step 3: Impact & Redline Deck */}
        <div
          className={`stepper-step-card ${currentStep === 3 ? "active" : ""} ${
            hasScanRun && materialAlertsCount === 0 ? "completed" : ""
          }`}
          onClick={() => onSelectStep(3)}
          role="button"
          tabIndex={0}
        >
          <div className="step-card-num">3</div>
          <div className="step-card-content">
            <div className="step-card-title">
              <span className="step-badge tool-badge-3">Tool ③</span>
              <span>Impact & Redlines</span>
            </div>
            <div className="step-card-desc">Triage, Redline & Notify</div>
            <div className="step-card-status">
              {!hasScanRun ? (
                <span className="status-pill status-neutral">○ Awaiting Scan</span>
              ) : materialAlertsCount > 0 ? (
                <span className="status-pill status-danger">
                  🚨 {materialAlertsCount} Material Alert{materialAlertsCount > 1 ? "s" : ""}
                </span>
              ) : totalMatchesCount > 0 ? (
                <span className="status-pill status-warning">
                  ℹ {totalMatchesCount} Related (Non-material)
                </span>
              ) : (
                <span className="status-pill status-success">✓ 0 Conflicts (Clean)</span>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
