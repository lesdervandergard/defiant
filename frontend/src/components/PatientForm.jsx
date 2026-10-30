import { useState } from "react";
import { SelectField, TextArea, TextField } from "./FormFields";
import { ErrorBanner } from "./ui";
import { GENDERS, STATUSES, label, validatePatient } from "../services/validation";

const EMPTY = {
  first_name: "", last_name: "", date_of_birth: "", gender: "unknown",
  phone: "", email: "", address: "", medical_history: "", status: "active",
};

export default function PatientForm({ initial, onSubmit, onCancel }) {
  const [form, setForm] = useState({ ...EMPTY, ...initial });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (v) => setForm((f) => ({ ...f, [k]: v }));

  const submit = async (e) => {
    e.preventDefault();
    const v = validatePatient(form);
    setErrors(v);
    if (Object.keys(v).length) return;
    setBusy(true);
    setError(null);
    const payload = Object.fromEntries(
      Object.entries(form).map(([k, val]) => [k, val === "" ? null : val])
    );
    try {
      await onSubmit(payload);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} noValidate>
      <ErrorBanner message={error} />
      <div className="form-grid">
        <TextField label="First name" value={form.first_name} error={errors.first_name} onChange={set("first_name")} />
        <TextField label="Last name" value={form.last_name} error={errors.last_name} onChange={set("last_name")} />
        <TextField label="Date of birth" type="date" value={form.date_of_birth} error={errors.date_of_birth} onChange={set("date_of_birth")} />
        <SelectField label="Gender" value={form.gender} options={GENDERS} format={label} onChange={set("gender")} />
        <TextField label="Phone" value={form.phone} error={errors.phone} onChange={set("phone")} />
        <TextField label="Email" type="email" value={form.email} error={errors.email} onChange={set("email")} />
        <SelectField label="Status" value={form.status} options={STATUSES} format={label} onChange={set("status")} />
        <TextField label="Address" value={form.address} onChange={set("address")} />
      </div>
      <TextArea label="Medical history" value={form.medical_history} onChange={set("medical_history")} />
      <div className="modal-actions">
        <button type="button" className="btn btn-ghost" onClick={onCancel}>
          Cancel
        </button>
        <button className="btn btn-primary" disabled={busy}>
          {busy ? "Saving…" : "Save patient"}
        </button>
      </div>
    </form>
  );
}
