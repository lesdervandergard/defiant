import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

export default function Layout() {
  const { user, logout, isClinician } = useAuth();
  const [open, setOpen] = useState(false);
  const links = [
    ["/", "Dashboard", true],
    ["/patients", "Patients", true],
    ["/reports", "Reports", isClinician],
    ["/admin", "Administration", user.role === "admin"],
    ["/profile", "My Account", true],
  ].filter(([, , show]) => show);

  return (
    <div className="shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <aside className={`sidebar ${open ? "open" : ""}`}>
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">
            ✚
          </span>
          <div>
            <div className="brand-name">DEFIANT</div>
            <div className="brand-sub">Healthcare Management Platform</div>
          </div>
        </div>
        <nav aria-label="Main navigation">
          {links.map(([to, text]) => (
            <NavLink key={to} to={to} end={to === "/"} onClick={() => setOpen(false)}>
              {text}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          <div className="whoami">
            <strong>{user.full_name}</strong>
            <span>{user.role}</span>
          </div>
          <button className="btn btn-ghost-light" onClick={logout}>
            Sign out
          </button>
        </div>
      </aside>
      <div className="content">
        <header className="topbar">
          <button className="icon-btn menu-btn" aria-label="Toggle navigation" aria-expanded={open} onClick={() => setOpen(!open)}>
            ☰
          </button>
          <span className="tagline">Healthcare intelligence. Connected care.</span>
        </header>
        <main id="main" tabIndex={-1}>
          <Outlet />
        </main>
        <footer className="footer">Synthetic demo data only · Not HIPAA certified</footer>
      </div>
    </div>
  );
}
