import { label } from "../services/validation";

export const Badge = ({ value }) => <span className={`badge badge-${value}`}>{label(value)}</span>;

export const StatCard = ({ title, value, tone = "teal", hint }) => (
  <div className={`stat-card tone-${tone}`}>
    <div className="stat-value">{value ?? "—"}</div>
    <div className="stat-title">{title}</div>
    {hint && <div className="stat-hint">{hint}</div>}
  </div>
);

export const Spinner = () => (
  <div className="spinner" role="status" aria-label="Loading">
    Loading…
  </div>
);

export const ErrorBanner = ({ message }) =>
  message ? (
    <div className="banner banner-error" role="alert">
      {message}
    </div>
  ) : null;

export function Pagination({ page, pageSize, total, onPage }) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  return (
    <nav className="pagination" aria-label="Pagination">
      <button className="btn btn-ghost" disabled={page <= 1} onClick={() => onPage(page - 1)}>
        Previous
      </button>
      <span>
        Page {page} of {pages} · {total} total
      </span>
      <button className="btn btn-ghost" disabled={page >= pages} onClick={() => onPage(page + 1)}>
        Next
      </button>
    </nav>
  );
}
