import Sidebar from "@/components/Sidebar";

export default function WeatherPage() {
  return (
    <div className="app-shell">
      <Sidebar />

      <main className="main-content">
        <header className="page-header">
          <div>
            <h1>Local Weather</h1>
            <p>Public weather information for the monitoring location</p>
          </div>
        </header>

        <section className="hero-card">
          <div>
            <p className="hero-label">Weather Integration</p>

            <h2>☀️ -- °C</h2>

            <p>
              Public weather information will appear here separately
              from the physical SHT31 sensor readings.
            </p>
          </div>
        </section>
      </main>
    </div>
  );
}
