import { useState } from "react";

// View: a plain create/edit form driven entirely by a resource's
// createFields/editFields config — no resource-specific JSX anywhere.
export default function ResourceForm({ title, fields, initialValues, saving, error, onSubmit, onCancel }) {
  const [values, setValues] = useState(() => {
    const defaults = {};
    for (const field of fields) defaults[field.key] = initialValues?.[field.key] ?? "";
    return defaults;
  });

  function handleChange(key, value) {
    setValues((prev) => ({ ...prev, [key]: value }));
  }

  function handleSubmit(event) {
    event.preventDefault();
    onSubmit(values);
  }

  return (
    <div className="modal-backdrop" onClick={onCancel}>
      <form className="modal-panel" onClick={(event) => event.stopPropagation()} onSubmit={handleSubmit}>
        <h2>{title}</h2>

        {fields.map((field) => (
          <label key={field.key} className="form-field">
            <span>
              {field.label}
              {field.required && <span className="required-mark"> *</span>}
            </span>
            <input
              type="text"
              value={values[field.key]}
              required={field.required}
              onChange={(event) => handleChange(field.key, event.target.value)}
            />
          </label>
        ))}

        {error && <p className="error-banner">{error}</p>}

        <div className="modal-actions">
          <button type="button" className="btn-secondary" onClick={onCancel} disabled={saving}>
            Cancel
          </button>
          <button type="submit" className="btn-primary" disabled={saving}>
            {saving ? "Saving…" : "Save"}
          </button>
        </div>
      </form>
    </div>
  );
}
