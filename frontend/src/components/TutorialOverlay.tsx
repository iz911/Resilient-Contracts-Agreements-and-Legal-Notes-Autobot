import React, { useState } from "react";
import type { TutorialStep } from "../types";

interface Props {
  steps: TutorialStep[];
  mode: "tutorial" | "workspace";
  onSwitchMode: (newMode: "tutorial" | "workspace") => void;
}

export const TutorialOverlay: React.FC<Props> = ({
  steps,
  mode,
  onSwitchMode,
}) => {
  const [currentStepIdx, setCurrentStepIdx] = useState(0);
  const [minimized, setMinimized] = useState(false);

  if (mode === "workspace") {
    return (
      <div className="mode-toggle-banner workspace-banner">
        <span>📂 <strong>Workspace Mode</strong> (Working with firm precedents)</span>
        <button
          className="btn-mode-switch"
          onClick={() => onSwitchMode("tutorial")}
        >
          🎓 Switch to Guided Tutorial
        </button>
      </div>
    );
  }

  if (steps.length === 0) return null;
  const step = steps[currentStepIdx] || steps[0];

  return (
    <div className={`tutorial-card ${minimized ? "tutorial-minimized" : ""}`}>
      <div className="tutorial-header">
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <span className="tutorial-pill">🎓 Tutorial Sandbox</span>
          <span className="tutorial-counter">
            Step {currentStepIdx + 1} of {steps.length}
          </span>
        </div>
        <div style={{ display: "flex", gap: "6px" }}>
          <button
            className="btn-ghost-sm"
            onClick={() => setMinimized(!minimized)}
            title={minimized ? "Expand Tutorial" : "Minimize Tutorial"}
          >
            {minimized ? "▲ Expand" : "▼ Minimize"}
          </button>
          <button
            className="btn-ghost-sm"
            onClick={() => onSwitchMode("workspace")}
            title="Switch to firm workspace mode"
          >
            Switch to Workspace
          </button>
        </div>
      </div>

      {!minimized && (
        <div className="tutorial-body">
          <div className="tutorial-title">{step.title}</div>
          <div className="tutorial-instruction">{step.instruction}</div>
          <div className="tutorial-target-hint">
            <span>Target:</span> <code>{step.target_component}</code>
          </div>

          <div className="tutorial-footer">
            <button
              disabled={currentStepIdx === 0}
              onClick={() => setCurrentStepIdx((i) => Math.max(0, i - 1))}
              className="btn-secondary-sm"
            >
              ← Previous
            </button>
            <div className="tutorial-dots">
              {steps.map((_, idx) => (
                <span
                  key={idx}
                  className={`dot ${idx === currentStepIdx ? "active" : ""}`}
                  onClick={() => setCurrentStepIdx(idx)}
                />
              ))}
            </div>
            {currentStepIdx < steps.length - 1 ? (
              <button
                onClick={() => setCurrentStepIdx((i) => Math.min(steps.length - 1, i + 1))}
                className="btn-primary-sm"
              >
                Next Step →
              </button>
            ) : (
              <button
                onClick={() => onSwitchMode("workspace")}
                className="btn-primary-sm"
              >
                Launch Workspace 🚀
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
