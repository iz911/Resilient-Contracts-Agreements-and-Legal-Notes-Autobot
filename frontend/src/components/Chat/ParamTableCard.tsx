import React, { useState } from "react";
import type { ParamTableWidget } from "../../types";

interface ParamTableCardProps {
  widget: ParamTableWidget;
  onConfirm: (tool: string, parameters: Record<string, any>) => Promise<void>;
}

export const ParamTableCard: React.FC<ParamTableCardProps> = ({
  widget,
  onConfirm,
}) => {
  // Initialize local form values from widget field specs
  const [formValues, setFormValues] = useState<Record<string, any>>(() => {
    const initial: Record<string, any> = {};
    widget.fields.forEach((f) => {
      initial[f.key] = f.value ?? "";
    });
    return initial;
  });

  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFieldChange = (key: string, val: any) => {
    setFormValues((prev) => ({ ...prev, [key]: val }));
  };

  const handleConfirmClick = async () => {
    setSubmitting(true);
    setError(null);
    try {
      await onConfirm(widget.tool, formValues);
      setSubmitted(true);
    } catch (e: any) {
      setError(e.message || "Failed to execute action");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className={`param-table-card ${submitted ? "executed" : ""}`}>
      <div className="param-table-header">
        <div className="param-table-title-row">
          <span className="param-table-icon">📋</span>
          <span className="param-table-title">{widget.title}</span>
          {submitted ? (
            <span className="param-status-badge success">✓ Executed</span>
          ) : (
            <span className="param-status-badge pending">Awaiting Confirmation</span>
          )}
        </div>
        <p className="param-table-description">{widget.description}</p>
      </div>

      <div className="param-table-body">
        <table className="param-interactive-table">
          <thead>
            <tr>
              <th style={{ width: "28%" }}>Parameter</th>
              <th style={{ width: "42%" }}>Value (Editable)</th>
              <th style={{ width: "30%" }}>Details / Hint</th>
            </tr>
          </thead>
          <tbody>
            {widget.fields.map((field) => {
              const currentValue = formValues[field.key];
              const isMissing = field.required && (!currentValue || currentValue === "");

              return (
                <tr key={field.key} className={isMissing && !submitted ? "missing-slot-row" : ""}>
                  <td className="param-field-name">
                    <strong>{field.label}</strong>
                    {field.required && <span className="param-required-star">*</span>}
                  </td>
                  <td className="param-field-input-cell">
                    {field.type === "select" ? (
                      <select
                        className="param-input select"
                        value={currentValue ?? ""}
                        disabled={submitting || submitted}
                        onChange={(e) => handleFieldChange(field.key, e.target.value)}
                      >
                        <option value="">-- Select Option --</option>
                        {field.options?.map((opt) => (
                          <option key={opt.value} value={opt.value}>
                            {opt.label}
                          </option>
                        ))}
                      </select>
                    ) : field.type === "textarea" ? (
                      <textarea
                        className="param-input textarea"
                        rows={2}
                        value={currentValue ?? ""}
                        placeholder={field.placeholder || "Enter details..."}
                        disabled={submitting || submitted}
                        onChange={(e) => handleFieldChange(field.key, e.target.value)}
                      />
                    ) : field.type === "boolean" ? (
                      <label className="param-checkbox-label">
                        <input
                          type="checkbox"
                          checked={Boolean(currentValue)}
                          disabled={submitting || submitted}
                          onChange={(e) => handleFieldChange(field.key, e.target.checked)}
                        />
                        <span>Enable</span>
                      </label>
                    ) : (
                      <input
                        type="text"
                        className={`param-input text ${isMissing ? "empty-highlight" : ""}`}
                        value={currentValue ?? ""}
                        placeholder={field.placeholder || (isMissing ? "Required - please specify" : "")}
                        disabled={submitting || submitted}
                        onChange={(e) => handleFieldChange(field.key, e.target.value)}
                      />
                    )}
                  </td>
                  <td className="param-field-help-cell">
                    {field.help_text ? (
                      <span className="param-help-text">{field.help_text}</span>
                    ) : isMissing && !submitted ? (
                      <span className="param-missing-warning">Required slot is blank</span>
                    ) : (
                      <span className="param-valid-text">✓ Ready</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {error && <div className="param-error-banner">{error}</div>}

      <div className="param-table-footer">
        {!submitted ? (
          <button
            type="button"
            className="param-confirm-btn"
            disabled={submitting}
            onClick={handleConfirmClick}
          >
            {submitting ? "Processing Engine..." : `✓ ${widget.submit_label}`}
          </button>
        ) : (
          <div className="param-executed-notice">
            <span>Action completed. Review the execution outputs below.</span>
          </div>
        )}
      </div>
    </div>
  );
};
