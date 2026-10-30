import { useState } from "react";
import { SelectField, TextArea, TextField } from "./FormFields";
import { ErrorBanner } from "./ui";
import { CATEGORIES, PRIORITIES, label, validateRecord } from "../services/validation";

export default function RecordForm({ initial, onSubmit, onCancel }) {
  const [form, setForm] = useState({ category: "visit_note", priority: "routine", title: "", content: "", ...initial });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (v) => setForm((f) => ({ ...f, [k]: v }));

  const submit = async (e) => {
    e.preventDefault();
    const v = validateRecord(form);
    setErrors(v);
    if (Object.keys(v).length) return;
    setBusy(true);
    setError(null);
    try {
      await onSubmit({ category: form.category, priority: form.priority, title: form.title, content: form.content || null });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} noValidate>
      <ErrorBanner message={error} />
      <div className="form-grid">
        <SelectField label="Category" value={form.category} options={CATEGORIES} format={label} error={errors.category} onChange={set("category")} />
        <SelectField label="Priority" value={form.priority} options={PRIORITIES} format={label} onChange={set("priority")} />
      </div>
      <TextField label="Title" value={form.title} error={errors.title} onChange={set("title")} />
      <TextArea label="Details" value={form.content} onChange={set("content")} />
      <div className="modal-actions">
        <button type="button" className="btn btn-ghost" onClick={onCancel}>
          Cancel
        </button>
        <button className="btn btn-primary" disabled={busy}>
          {busy ? "Saving…" : "Save record"}
        </button>
      </div>
    </form>
  );
}
