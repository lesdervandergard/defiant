import { TrendChart } from "../components/Charts";
import { ErrorBanner, Spinner, StatCard } from "../components/ui";
import { useAsync } from "../hooks/useAsync";
import { useAuth } from "../hooks/useAuth";
import { api } from "../services/api";

export default function Dashboard() {
  const { user } = useAuth();
  const { data, loading, error, reload } = useAsync(() => api.dashboard(), []);

  if (loading && !data) return <Spinner />;
  if (error) return <ErrorBanner message={error} />;
  const { metrics: m, trend, recent_activity, notifications } = data;

  const dismiss = async (id) => {
    await api.markRead(id);
    reload();
  };

  return (
    <>
      <h1>Welcome back, {user.full_name.split(" ")[0]}</h1>
      <section className="grid stats" aria-label="Key metrics">
        <StatCard title="Patient records" value={m.total_patients.toLocaleString()} />
        <StatCard title="Active patients" value={m.active_patients.toLocaleString()} tone="blue" />
        <StatCard title="Active providers" value={m.active_providers} tone="indigo" />
        <StatCard title="Critical records" value={m.critical_records} tone="red" hint={`${m.records_this_week} new this week`} />
      </section>
      <div className="grid two">
        <section className="card">
          <h2>Records created (last 6 months)</h2>
          <TrendChart data={trend} />
        </section>
        <section className="card">
          <h2>Notifications</h2>
          {notifications.length === 0 ? (
            <p className="empty">You're all caught up.</p>
          ) : (
            <ul className="list">
              {notifications.map((n) => (
                <li key={n.id} className={`alert alert-${n.level}`}>
                  <span>{n.message}</span>
                  <button className="btn btn-ghost" onClick={() => dismiss(n.id)}>
                    Dismiss
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
      <section className="card">
        <h2>Recent activity</h2>
        {recent_activity.length === 0 ? (
          <p className="empty">No recent activity.</p>
        ) : (
          <ul className="list">
            {recent_activity.map((a) => (
              <li key={a.id}>
                <span>{a.text}</span>
                <time dateTime={a.at}>{new Date(a.at).toLocaleString()}</time>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
