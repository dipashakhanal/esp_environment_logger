import Sidebar from "@/components/Sidebar";

export default function DeviceSetupPage() {
  return (
    <div className="app-shell">
      <Sidebar />

      <main className="main-content">
        <header className="page-header">
          <div>
            <h1>Device Setup</h1>
            <p>Configure the Environmental Monitoring System</p>
          </div>
        </header>

        <section className="hero-card">
          <div style={{ width: "100%", maxWidth: "650px" }}>

            <p className="hero-label">ESP32 Configuration</p>

            <div style={{ marginTop: "20px" }}>
              <p>Device</p>

              <select style={{ width: "100%" }}>
                <option>Indoor ESP32</option>
                <option>Outdoor ESP32</option>
              </select>
            </div>

            <div style={{ marginTop: "18px" }}>
              <p>Wi-Fi Name</p>

              <input
                type="text"
                placeholder="Enter Wi-Fi network name"
                style={{ width: "100%" }}
              />
            </div>

            <div style={{ marginTop: "18px" }}>
              <p>Wi-Fi Password</p>

              <input
                type="password"
                placeholder="Enter Wi-Fi password"
                style={{ width: "100%" }}
              />
            </div>

            <div style={{ marginTop: "18px" }}>
              <p>Update Interval</p>

              <select style={{ width: "100%" }} defaultValue="15">
                <option value="5">5 minutes</option>
                <option value="10">10 minutes</option>
                <option value="15">15 minutes</option>
                <option value="30">30 minutes</option>
                <option value="60">60 minutes</option>
              </select>
            </div>

            <button
              className="primary-button"
              style={{ marginTop: "25px" }}
            >
              Configure ESP32
            </button>

          </div>
        </section>
      </main>
    </div>
  );
}
