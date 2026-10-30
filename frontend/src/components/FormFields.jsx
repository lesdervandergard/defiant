import { useId } from "react";

export function Field({ label, error, children }) {
  const id = useId();
  const child = children({ id, "aria-invalid": !!error, "aria-describedby": error ? `${id}-err` : undefined });
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {child}
      {error && (
        <span id={`${id}-err`} className="field-error" role="alert">
          {error}
        </span>
      )}
    </div>
  );
}

export function TextField({ label, error, value, onChange, ...rest }) {
  return (
    <Field label={label} error={error}>
      {(a11y) => <input {...a11y} {...rest} value={value ?? ""} onChange={(e) => onChange(e.target.value)} />}
    </Field>
  );
}

export function SelectField({ label, error, value, onChange, options, placeholder, format = (o) => o }) {
  return (
    <Field label={label} error={error}>
      {(a11y) => (
        <select {...a11y} value={value ?? ""} onChange={(e) => onChange(e.target.value)}>
          {placeholder && <option value="">{placeholder}</option>}
          {options.map((o) => (
            <option key={o} value={o}>
              {format(o)}
            </option>
          ))}
        </select>
      )}
    </Field>
  );
}

export function TextArea({ label, error, value, onChange, ...rest }) {
  return (
    <Field label={label} error={error}>
      {(a11y) => <textarea {...a11y} rows={4} {...rest} value={value ?? ""} onChange={(e) => onChange(e.target.value)} />}
    </Field>
  );
}
