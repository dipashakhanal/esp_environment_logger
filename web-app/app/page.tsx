"use client";

import {
  useEffect,
  useState,
} from "react";

import Sidebar from "@/components/Sidebar";
import SensorCard from "@/components/SensorCard";

import type {
  EnvironmentReading,
} from "@/types/environment";

import {
  displayNumber,
  displayTimestamp,
  latestValue,
  loadEnvironmentData,
  sensorStatus,
} from "@/services/environmentalData";

export default function Home() {
  const [rows, setRows] =
    useState<EnvironmentReading[]>([]);

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState("");

  async function loadData() {
    try {
      setError("");

      const records =
        await loadEnvironmentData();

      setRows(records);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not load environmental data."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();

    const timer = window.setInterval(
      loadData,
      60000
    );

    return () =>
      window.clearInterval(timer);
  }, []);

  const status =
    sensorStatus(rows);

  const online =
    status.online;

  const indoorTemp =
    online
      ? displayNumber(
          latestValue(
            rows,
            "indoor_temperature"
          ),
          " °C",
          1
        )
      : "--";

  const indoorHumidity =
    online
      ? displayNumber(
          latestValue(
            rows,
            "indoor_humidity"
          ),
          " %",
          0
        )
      : "--";

  const outdoorTemp =
    online
      ? displayNumber(
          latestValue(
            rows,
            "outdoor_temperature"
          ),
          " °C",
          1
        )
      : "--";

  const outdoorHumidity =
    online
      ? displayNumber(
          latestValue(
            rows,
            "outdoor_humidity"
          ),
          " %",
          0
        )
      : "--";

  return (
    <div className="app-shell">

      <Sidebar />

      <main className="main-content">

        <header className="page-header">
          <div>
            <h1>
              Environmental Overview
            </h1>

            <p>
              Live indoor and outdoor monitoring
            </p>
          </div>

          <div
            className={
              online
                ? "status-badge status-online"
                : "status-badge"
            }
          >
            ● {status.text}
          </div>
        </header>

        {error && (
          <div className="error-message">
            {error}
          </div>
        )}

        <section className="hero-card">

          <div>
            <p className="hero-label">
              {online
                ? "Outdoor Conditions Now"
                : "Outdoor Sensor Not Currently Reporting"}
            </p>

            <h2>
              {loading
                ? "Loading..."
                : outdoorTemp}
            </h2>

            <p>
              {online
                ? `SHT31 humidity: ${outdoorHumidity}`
                : `Last sensor record: ${displayTimestamp(
                    status.timestamp
                  )}`}
            </p>
          </div>

        </section>

        <section className="sensor-grid">

          <SensorCard
            title="Indoor Temperature"
            value={indoorTemp}
            subtitle={
              online
                ? "SHT31 indoor sensor"
                : "No recent sensor data"
            }
          />

          <SensorCard
            title="Indoor Humidity"
            value={indoorHumidity}
            subtitle={
              online
                ? "Relative humidity"
                : "No recent sensor data"
            }
          />

          <SensorCard
            title="Outdoor Temperature"
            value={outdoorTemp}
            subtitle={
              online
                ? "SHT31 outdoor sensor"
                : "No recent sensor data"
            }
          />

          <SensorCard
            title="Outdoor Humidity"
            value={outdoorHumidity}
            subtitle={
              online
                ? "Relative humidity"
                : "No recent sensor data"
            }
          />

        </section>

        <section className="info-grid">

          <div className="info-card">
            <p>System Status</p>

            <h3>
              {online
                ? "Online"
                : "Offline / Stale"}
            </h3>

            <small>
              {status.detail}
            </small>
          </div>

          <div className="info-card">
            <p>Recording Interval</p>

            <h3>15 min</h3>

            <small>
              Current setting
            </small>
          </div>

          <div className="info-card">
            <p>Data Source</p>

            <h3>Google Sheets</h3>

            <small>
              {rows.length} environmental records
            </small>
          </div>

        </section>

      </main>
    </div>
  );
}
