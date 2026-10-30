import { useState } from "react";
import DataTable from "../components/DataTable";
import { ErrorBanner, Spinner } from "../components/ui";
import { useAsync } from "../hooks/useAsync";
import { useAuth } from "../hooks/useAuth";
import { useToast } from "../hooks/useToast";
import { api } from "../services/api";

export function AdminPage() {
  const { user } = useAuth();
  const { notify } = useToast();
  const users = useAsync(() => api.users(), []);
  const [action, setAction] = useState("");
  const logs = useAsync(() => api.auditLogs({ action, limit: 100 }), [action]);

  const update = async (id, data) => {
    try {
      await api.updateUser(id, data);
      notify("User updated");
      users.reload();
    } catch (e) {
      notify(e.message, "error");
    }
  };

  const userCols = [
    { key: "full_name", header: "Name" },
    { key: "email", header: "Email" },
    {
      key: "role",
      header: "Role",
      render: (u) => (
        <select aria-label={`Role for ${u.email}`} value={u.role} disabled={u.id === user.id}
          onChange={(e) => update(u.id, { role: e.target.value })}>
          {["admin", "provider", "user"].map((r) => <option key={r}>{r}</option>)}
        </select>
      ),
    },
    {
      key: "is_active",
      header: "Active",
      render: (u) => (
        <input type="checkbox" aria-label={`Active: ${u.email}`} checked={u.is_active} disabled={u.id === user.id}
          onChange={(e) => update(u.id, { is_active: e.target.checked })} />
      ),
    },
  ];

  const logCols = [
    { key: "created_at", header: "Time", render: (l) => new Date(l.created_at).toLocaleString() },
    { key: "action", header: "Action" },
    { key: "resource", header: "Resource", render: (l) => `${l.resource_type || "-"} ${l.resource_id || ""}` },
    { key: "user_id", header: "User ID", render: (l) => l.user_id ?? "—" },
    { key: "ip_address", header: "IP", render: (l) => l.ip_address || "—" },
  ];

  return (
    <>
      <h1>Administration</h1>
      <section className="card">
        <h2>Users</h2>
        <ErrorBanner message={users.error} />
        {users.loading && !users.data ? <Spinner /> : <DataTable columns={userCols} rows={users.data} caption="Users" />}
      </section>
      <section className="card">
        <h2>Audit log</h2>
        <div className="filters">
          <div className="field">
            <label htmlFor="audit-action">Filter by action</label>
            <select id="audit-action" value={action} onChange={(e) => setAction(e.target.value)}>
              <option value="">All</option>
              {["auth.login", "auth.login_failed", "auth.logout", "patient.view", "patient.create", "patient.update",
                "patient.delete", "record.view", "record.create", "record.update", "record.delete", "report.export",
                "user.admin_update", "attachment.download"].map((a) => <option key={a}>{a}</option>)}
            </select>
          </div>
        </div>
        <ErrorBanner message={logs.error} />
        {logs.loading && !logs.data ? <Spinner /> : <DataTable columns={logCols} rows={logs.data} caption="Audit log" />}
      </section>
    </>
  );
}

export function ProfilePage() {
  const { user, setUser } = useAuth();
  const { notify } = useToast();
  const [name, setName] = useState(user.full_name);
  const [pw, setPw] = useState({ current: "", next: "" });
  const [err, setErr] = useState(null);

  const save = async (e) => {
    e.preventDefault();
    setErr(null);
    try {
      const body = { full_name: name };
      if (pw.next) {
        body.password = pw.next;
        body.current_password = pw.current;
      }
      setUser(await api.updateMe(body));
      setPw({ current: "", next: "" });
      notify("Profile updated");
    } catch (e2) {
      setErr(e2.message);
    }
  };

  return (
    <>
      <h1>My account</h1>
      <section className="card narrow">
        <p className="muted">{user.email} · role: {user.role}</p>
        <ErrorBanner message={err} />
        <form onSubmit={save}>
          <div className="field"><label htmlFor="pf-name">Full name</label>
            <input id="pf-name" value={name} onChange={(e) => setName(e.target.value)} minLength={2} required /></div>
          <div className="field"><label htmlFor="pf-cur">Current password</label>
            <input id="pf-cur" type="password" autoComplete="current-password" value={pw.current} onChange={(e) => setPw({ ...pw, current: e.target.value })} /></div>
          <div className="field"><label htmlFor="pf-new">New password</label>
            <input id="pf-new" type="password" autoComplete="new-password" value={pw.next} onChange={(e) => setPw({ ...pw, next: e.target.value })} /></div>
          <button className="btn btn-primary">Save changes</button>
        </form>
      </section>
    </>
  );
}
