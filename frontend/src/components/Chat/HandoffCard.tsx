import React from "react";
import type { HandoffWidget } from "../../types";

interface HandoffCardProps {
  widget: HandoffWidget;
  onHandoff: (docId: number, clauseId?: number) => void;
}

export const HandoffCard: React.FC<HandoffCardProps> = ({
  widget,
  onHandoff,
}) => {
  return (
    <div className="handoff-card">
      <div className="handoff-card-header">
        <span className="handoff-card-icon">🏛️</span>
        <div className="handoff-card-title-box">
          <div className="handoff-card-title">Human Verification Required</div>
          <div className="handoff-card-subtitle">
            {widget.doc_title} {widget.clause_ref ? `(Clause ${widget.clause_ref})` : ""}
          </div>
        </div>
      </div>

      <p className="handoff-card-message">{widget.message}</p>

      <div className="handoff-card-action">
        <button
          type="button"
          className="handoff-btn"
          onClick={() => onHandoff(widget.doc_id, widget.clause_id)}
          title="Switch to Workbench to inspect and confirm labels"
        >
          {widget.button_label}
        </button>
      </div>
    </div>
  );
};
