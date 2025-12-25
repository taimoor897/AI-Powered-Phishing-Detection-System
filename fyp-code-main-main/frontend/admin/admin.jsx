import React, { useState, useEffect } from "react";

const API_BASE = "http://127.0.0.1:5002";


export default function AdminPanel() {
  const [page, setPage] = useState("dashboard");

  const navItems = [
    { id: "dashboard", label: "Dashboard", icon: "🏠" },
    { id: "monitor", label: "Monitor", icon: "📡" },
    { id: "logs", label: "Logs", icon: "📁" },
    { id: "testing", label: "Manual Testing", icon: "🧪" },
    { id: "settings", label: "Settings", icon: "⚙️" }
  ];

  return (
    <div className="admin-root">
      <StyleBlock />
      <aside className="sidebar">
        <div className="brand">
          <h2>PhishSight</h2>
          <p className="brand-sub">Admin</p>
        </div>

        <nav className="side-nav">
          {navItems.map(n => (
            <button
              key={n.id}
              className={`nav-btn ${page === n.id ? "active" : ""}`}
              onClick={() => setPage(n.id)}
            >
              <span className="nav-ic">{n.icon}</span>
              <span className="nav-label">{n.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">v1.0 • RF Models</div>
      </aside>

      <main className="main-area">
        <header className="navbar">
          <h2>Admin Dashboard</h2>
        </header>

        <div className="App">
          {page === "dashboard" && <Dashboard />}
          {page === "monitor" && <Monitor />}
          {page === "logs" && <Logs />}
          {page === "testing" && <Testing />}
          {page === "settings" && <Settings />}
        </div>

        <footer className="footer">© {new Date().getFullYear()} PhishSight</footer>
      </main>
    </div>
  );
}

/* ===========================
   DASHBOARD — uses /admin/stats
=========================== */
function Dashboard() {
  const [stats, setStats] = useState(null);

  useEffect(() => {
    fetch(`${API_BASE}/admin/stats`)
      .then(res => res.json())
      .then(setStats)
      .catch(err => console.error(err));
  }, []);

  if (!stats) return <p>Loading stats...</p>;

  return (
    <div>
      <section className="header">
        <h1>Overview</h1>
        <p>System summary and recent activity</p>
      </section>

      <div className="grid-container">
        <div className="card">
          <h3>Total Scans</h3>
          <p className="stat big">{stats.total_scans}</p>
        </div>

        <div className="card">
          <h3>Phishing Detected</h3>
          <p className="stat danger">{stats.phishing_detected}</p>
        </div>

        <div className="card">
          <h3>Average Accuracy</h3>
          <p className="stat">{stats.accuracy}%</p>
        </div>
      </div>
    </div>
  );
}

/* ===========================
   MONITOR — uses /admin/system_logs
=========================== */
function Monitor() {
  const [feed, setFeed] = useState([]);

  useEffect(() => {
    const int = setInterval(() => {
      fetch(`${API_BASE}/admin/system_logs`)
        .then(r => r.json())
        .then(setFeed)
        .catch(() => {});
    }, 2000);

    return () => clearInterval(int);
  }, []);

  return (
    <div>
      <h1 className="header">System Monitor</h1>
      <div className="card">
        {feed.map((log, i) => (
          <div key={i} className="result-card">
            <h3>{log.type} — {log.time}</h3>
            <p>{log.message}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

/* ===========================
   LOGS — combine 3 endpoints:
   /admin/email_logs
   /admin/domain_logs
   /admin/detections
=========================== */
function Logs() {
  const [data, setData] = useState([]);

  useEffect(() => {
    async function load() {
      const email = await fetch(`${API_BASE}/admin/email_logs`).then(r => r.json());
      const domain = await fetch(`${API_BASE}/admin/domain_logs`).then(r => r.json());
      const sql = await fetch(`${API_BASE}/admin/detections`).then(r => r.json());

      const merged = [
        ...email.map(x => ({ ...x, type: "Email" })),
        ...domain.map(x => ({ ...x, type: "Domain" })),
        ...sql.map(x => ({ ...x, type: "SQL" }))
      ];

      setData(merged);
    }
    load();
  }, []);

  return (
    <div>
      <h1 className="header">Logs</h1>
      <div className="card">
        <table className="logs-table">
          <thead>
            <tr><th>#</th><th>Type</th><th>Input</th><th>Prediction</th></tr>
          </thead>
          <tbody>
            {data.map((l, i) => (
              <tr key={i}>
                <td>{i + 1}</td>
                <td>{l.type}</td>
                <td>{l.input || l.query || l.email || l.domain}</td>
                <td>{l.prediction || l.result}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/* ===========================
   MANUAL TESTING — uses:
   /predict/email
   /predict/domain
   /predict/sql
=========================== */
function Testing() {
  const [email, setEmail] = useState("");
  const [domain, setDomain] = useState("");
  const [sql, setSql] = useState("");

  const [resEmail, setResEmail] = useState(null);
  const [resDomain, setResDomain] = useState(null);
  const [resSQL, setResSQL] = useState(null);

  const testAll = async () => {
    if (email)
      setResEmail(await (await fetch(`${API_BASE}/predict/email`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email })
      })).json());

    if (domain)
      setResDomain(await (await fetch(`${API_BASE}/predict/domain`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ domain })
      })).json());

    if (sql)
      setResSQL(await (await fetch(`${API_BASE}/predict/sql`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: sql })
      })).json());
  };

  return (
    <div>
      <h1 className="header">Manual Testing</h1>
      <div className="card">

        <textarea rows="3" placeholder="Test email…" onChange={e => setEmail(e.target.value)} />
        <input placeholder="Test domain…" onChange={e => setDomain(e.target.value)} />
        <textarea rows="3" placeholder="Test SQL…" onChange={e => setSql(e.target.value)} />

        <button className="primary-btn" onClick={testAll}>Run Tests</button>

        {(resEmail || resDomain || resSQL) && (
          <div className="result-card">
            {resEmail && <p><strong>Email:</strong> {JSON.stringify(resEmail)}</p>}
            {resDomain && <p><strong>Domain:</strong> {JSON.stringify(resDomain)}</p>}
            {resSQL && <p><strong>SQL:</strong> {JSON.stringify(resSQL)}</p>}
          </div>
        )}
      </div>
    </div>
  );
}

/* ===========================
   SETTINGS — static
=========================== */
function Settings() {
  return (
    <div>
      <h1 className="header">Settings</h1>
      <div className="card">
        <p>Nothing to configure yet.</p>
      </div>
    </div>
  );
}

function StyleBlock() {
  // user's CSS injected so this file is standalone
  const css = `
/* ===== Base ===== */
:root { --bg1: #0f172a; --bg2: #1e3a8a; }
.admin-root { display: flex; min-height: 100vh; font-family: 'Inter', sans-serif; color: #f8fafc; background: linear-gradient(135deg, var(--bg1), var(--bg2)); }

/* Sidebar */
.sidebar { width: 260px; padding: 20px; background: rgba(255,255,255,0.04); backdrop-filter: blur(8px); box-shadow: 2px 0 20px rgba(0,0,0,0.4); display:flex; flex-direction:column; }
.brand { text-align:left; margin-bottom: 12px; }
.brand h2 { margin:0; color:#93c5fd; }
.brand-sub { margin:0; opacity:0.7; font-size:0.9rem; }
.side-nav { display:flex; flex-direction:column; gap:8px; margin-top: 12px; }
.nav-btn { display:flex; align-items:center; gap:12px; padding:10px 12px; border-radius:10px; border:none; background:transparent; color:inherit; cursor:pointer; text-align:left; }
.nav-btn:hover { background: rgba(255,255,255,0.03); }
.nav-btn.active { background: linear-gradient(90deg, rgba(59,130,246,0.12), rgba(99,102,241,0.08)); box-shadow: inset 0 0 0 1px rgba(99,102,241,0.06); }
.nav-ic { width:28px; text-align:center; }
.nav-label { font-weight:600; }
.sidebar-footer { margin-top:auto; opacity:0.7; font-size:0.85rem; }

/* Main area */
.main-area { flex:1; padding: 20px 36px; display:flex; flex-direction:column; }
.navbar { background: rgba(255, 255, 255, 0.04); backdrop-filter: blur(10px); padding: 12px 18px; text-align: left; box-shadow: 0 2px 10px rgba(0,0,0,0.3); border-radius: 12px; }
.navbar h2 { margin:0; color:#fff; }

.App { padding: 18px 0; }
.header { margin: 12px 0; }
.header h1 { font-size:1.6rem; margin:0 0 6px; }
.header p { opacity:0.85; }

.grid-container { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1rem; margin-top: 12px; }
.card { background: rgba(255, 255, 255, 0.06); backdrop-filter: blur(10px); border-radius: 12px; padding: 16px; box-shadow: 0 8px 20px rgba(0,0,0,0.35); }
.card h3 { margin-top:0; color:#fff; }
.stat { font-size:1.6rem; margin:8px 0; }
.stat.danger { color:#ef4444; }

/* result/list */
.gmail-section { padding:12px; }
.email-list { list-style:none; padding:0; margin:0; }
.email-list li { padding:10px; border-radius:8px; margin-bottom:8px; background: rgba(255,255,255,0.02); }
.email-list li.phish { border-left:6px solid #ef4444; color:#ef4444; }
.email-list li.legit { border-left:6px solid #22c55e; color:#22c55e; }

.result-card { margin: 12px 0; padding: 12px; border-radius: 10px; background: rgba(255,255,255,0.02); }
.result-card.danger { border-left:6px solid #ef4444; }
.result-card.safe { border-left:6px solid #22c55e; }

/* Tables */
.logs-table, .users-table { width:100%; border-collapse: collapse; }
.logs-table th, .logs-table td, .users-table th, .users-table td { padding:10px; text-align:left; border-bottom:1px solid rgba(255,255,255,0.03); }

/* Inputs */
input, textarea { width:100%; padding:8px 10px; margin-top:8px; border-radius:8px; border:none; background: rgba(255,255,255,0.9); color:#111; }
.primary-btn, .reset-btn { background: linear-gradient(90deg, #3b82f6, #6366f1); border:none; border-radius:10px; color:#fff; padding:8px 12px; cursor:pointer; }
.reset-btn { background: rgba(255,255,255,0.12); color:#e2e8f0; border:1px solid rgba(255,255,255,0.06); }

.footer { margin-top:20px; opacity:0.7; }

@media (max-width: 900px) {
  .sidebar { display:none; }
  .admin-root { flex-direction:column; }
  .main-area { padding: 12px; }
}
`;

  return <style>{css}</style>;
}
