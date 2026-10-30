import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { TextField } from "../components/FormFields";
import { ErrorBanner } from "../components/ui";
import { useAuth } from "../hooks/useAuth";
import { useToast } from "../hooks/useToast";
import { api } from "../services/api";
import { validateLogin, validateRegistration } from "../services/validation";

function AuthShell({ title, children, footer }) {
  return (
    <div className="auth-page">
      <div className="auth-hero">
        <div className="brand-name big">DEFIANT</div>
        <p className="hero-sub">HEALTHCARE MANAGEMENT PLATFORM</p>
        <p>Healthcare intelligence. Connected care.</p>
      </div>
      <div className="auth-card">
        <h1>{title}</h1>
        {children}
        <p className="auth-footer">{footer}</p>
      </div>
    </div>
  );
}

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ email: "", password: "" });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to={location.state?.from || "/"} replace />;

  const submit = async (e) => {
    e.preventDefault();
    const v = validateLogin(form);
    setErrors(v);
    if (Object.keys(v).length) return;
    setBusy(true);
    setError(null);
    try {
      await login(form.email, form.password);
      navigate(location.state?.from || "/", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthShell title="Sign in" footer={<>No account? <Link to="/register">Register</Link></>}>
      <form onSubmit={submit} noValidate>
        <ErrorBanner message={error} />
        <TextField label="Email" type="email" autoComplete="username" value={form.email} error={errors.email}
          onChange={(email) => setForm({ ...form, email })} />
        <TextField label="Password" type="password" autoComplete="current-password" value={form.password} error={errors.password}
          onChange={(password) => setForm({ ...form, password })} />
        <button className="btn btn-primary btn-block" disabled={busy}>
          {busy ? "Signing in…" : "Sign in"}
        </button>
      </form>
    </AuthShell>
  );
}

export function RegisterPage() {
  const navigate = useNavigate();
  const { notify } = useToast();
  const [form, setForm] = useState({ full_name: "", email: "", password: "", confirm: "" });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (v) => setForm({ ...form, [k]: v });

  const submit = async (e) => {
    e.preventDefault();
    const v = validateRegistration(form);
    setErrors(v);
    if (Object.keys(v).length) return;
    setBusy(true);
    setError(null);
    try {
      await api.register({ full_name: form.full_name, email: form.email, password: form.password });
      notify("Account created. Please sign in.");
      navigate("/login");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthShell title="Create account" footer={<>Already registered? <Link to="/login">Sign in</Link></>}>
      <form onSubmit={submit} noValidate>
        <ErrorBanner message={error} />
        <TextField label="Full name" value={form.full_name} error={errors.full_name} onChange={set("full_name")} />
        <TextField label="Email" type="email" value={form.email} error={errors.email} onChange={set("email")} />
        <TextField label="Password" type="password" autoComplete="new-password" value={form.password} error={errors.password} onChange={set("password")} />
        <TextField label="Confirm password" type="password" autoComplete="new-password" value={form.confirm} error={errors.confirm} onChange={set("confirm")} />
        <button className="btn btn-primary btn-block" disabled={busy}>
          {busy ? "Creating…" : "Create account"}
        </button>
      </form>
    </AuthShell>
  );
}
