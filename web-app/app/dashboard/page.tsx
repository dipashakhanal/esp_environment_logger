import Sidebar from "@/components/Sidebar";

export default function DashboardPage() {
  return (
    <div className="app-shell">
      <Sidebar />

      <main className="main-content">
        <header className="page-header">
          <div>
            <h1>Environmental Overview</h1>
            <p>Indoor and outdoor environmental monitoring</p>
          </div>

          <div className="status-badge">
            ● SENSOR OFFLINE
          </div>
        </header>

        <section className="hero-card">
          <div>
            <p className="hero-label">Outdoor Conditions</p>
            <h2>-- °C</h2>
            <p>No recent sensor data</p>
          </div>
        </section>

        <section className="info-grid">
          <div className="info-card">
            <p>System Status</p>
            <h3>Offline / Stale</h3>
          </div>

          <div className="info-card">
            <p>Recording Interval</p>
            <h3>15 min</h3>
          </div>

          <div className="info-card">
            <p>Data Source</p>
            <h3>Google Sheets</h3>
          </div>
        </section>
      </main>
    </div>
  );
}
