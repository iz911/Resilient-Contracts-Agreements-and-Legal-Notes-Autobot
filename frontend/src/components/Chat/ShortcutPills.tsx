import React from "react";

export interface ShortcutAction {
  id: string;
  label: string;
  icon: string;
  tooltip: string;
  contextPrompt: string;
}

export const SHORTCUT_ACTIONS: ShortcutAction[] = [
  {
    id: "anchor_clause",
    label: "Anchor Contract to Law",
    icon: "🏷️",
    tooltip: "Link contract clauses to Singapore Acts, Regulations, or Precedents",
    contextPrompt: "Anchor Master Services Agreement clause 5.3 to Goods and Services Tax Act 1993 s 16",
  },
  {
    id: "scan_regulatory",
    label: "Scan Regulatory Radar",
    icon: "📡",
    tooltip: "Ingest new Singapore gazettes, MAS/MOM circulars, or court rulings",
    contextPrompt: "Scan regulatory notice for GST 2024 rate hike",
  },
  {
    id: "run_triage",
    label: "Run Impact Triage",
    icon: "⚡",
    tooltip: "Audit template drift and indirect graph ripples across firm contracts",
    contextPrompt: "Audit template drift for Singapore GST 2024 across all contracts",
  },
  {
    id: "faq",
    label: "Ask Keystone / Help",
    icon: "❓",
    tooltip: "Ask questions about how Keystone works or where to find features",
    contextPrompt: "How does the Legal Contingency Graph work and where do I see it?",
  },
];

interface ShortcutPillsProps {
  activeAction: ShortcutAction | null;
  onSelectAction: (action: ShortcutAction) => void;
  onClearAction: () => void;
}

export const ShortcutPills: React.FC<ShortcutPillsProps> = ({
  activeAction,
  onSelectAction,
  onClearAction,
}) => {
  return (
    <div className="shortcut-pills-row">
      <div className="shortcut-pills-label">Quick Actions:</div>
      <div className="shortcut-pills-list">
        {SHORTCUT_ACTIONS.map((action) => {
          const isActive = activeAction?.id === action.id;
          return (
            <button
              key={action.id}
              type="button"
              className={`shortcut-pill-btn ${isActive ? "active" : ""}`}
              onClick={() => (isActive ? onClearAction() : onSelectAction(action))}
              title={action.tooltip}
            >
              <span className="shortcut-pill-icon">{action.icon}</span>
              <span className="shortcut-pill-text">{action.label}</span>
              {isActive && <span className="shortcut-pill-clear">✕</span>}
            </button>
          );
        })}
      </div>
    </div>
  );
};
