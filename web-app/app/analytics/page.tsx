"use client";

import { useEffect, useMemo, useState } from "react";

import Sidebar from "@/components/Sidebar";

import type { EnvironmentReading } from "@/types/environment";

import {
  filterRows,
  loadEnvironmentData,
  numericValues,
  type TimeRange,
} from "@/services/environmentalData";

function average(values: number[]) {
  if (!values.length) {
    return null;
  }

  return (
    values.reduce(
      (total, value) => total + value,
      0
    ) / values.length
  );
}

export default function AnalyticsPage() {
  const [rows, setRows] =
    useState<EnvironmentReading[]>([]);

  const [range, setRange] =
    useState<TimeRange>("Today");

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState("");

  useEffect(() => {
    loadEnvironmentData()
      .then(setRows)
      .catch((err) => {
        setError(
          err instanceof Error
            ? err.message
            : "Could not load environmental data."
        );
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  const filtered = useMemo(
    () => filterRows(rows, range),
    [rows, range]
  );

  const indoor = numericValues(
    filtered,
    "indoor_temperature"
  );

  const outdoor = numericValues(
    filtered,
    "outdoor_temperature"
  );

  const humidity = numericValues(
    filtered,
    "indoor_humidity"
  );

  const avgIndoor = average(indoor);
  const avgOutdoor = average(outdoor);
  const avgHumidity = average(humidity);

  const noData =
    indoor.length === 0 &&
    outdoor.length === 0;

  return (
    <div className="app-shell">
      <Sidebar />

      <main className="main-content">
        <header className="page-header">
          <div>
            <h1>Analytics</h1>
            <p>
              Easy-to-read environmental statistics
            </p>
          </div>
        </header>

        <section className="content-card">
          <div className="filter-row">
            <strong>Time Range</strong>

            <select
              value={range}
              onChange={(event) => {
                setRange(
                  event.target.value as TimeRange
                );
              }}
            >
              <option value="Today">
                Today
              </option>

              <option value="Last 7 Days">
                Last 7 Days
              </option>

              <option value="Last 30 Days">
                Last 30 Days
              </option>
            </select>
          </div>

          {error && (
            <div className="empty-state">
              {error}
            </div>
          )}

          {loading ? (
            <div className="empty-state">
              Loading environmental data...
            </div>
          ) : noData ? (
            <div className="empty-state">
              <h2>
                No sensor data for {range}
              </h2>

              <p>
                The monitoring system has no records
                inside this selected time range.
              </p>
            </div>
          ) : (
            <div className="analytics-chart">
              <h2>
                Temperature Statistics
              </h2>

              <div className="chart-table">
                <div>
                  <strong>Minimum</strong>

                  <span>
                    Indoor:{" "}
                    {indoor.length
                      ? Math.min(...indoor).toFixed(1)
                      : "--"}{" "}
                    °C
                  </span>

                  <span>
                    Outdoor:{" "}
                    {outdoor.length
                      ? Math.min(...outdoor).toFixed(1)
                      : "--"}{" "}
                    °C
                  </span>
                </div>

                <div>
                  <strong>Average</strong>

                  <span>
                    Indoor:{" "}
                    {avgIndoor !== null
                      ? avgIndoor.toFixed(1)
                      : "--"}{" "}
                    °C
                  </span>

                  <span>
                    Outdoor:{" "}
                    {avgOutdoor !== null
                      ? avgOutdoor.toFixed(1)
                      : "--"}{" "}
                    °C
                  </span>
                </div>

                <div>
                  <strong>Maximum</strong>

                  <span>
                    Indoor:{" "}
                    {indoor.length
                      ? Math.max(...indoor).toFixed(1)
                      : "--"}{" "}
                    °C
                  </span>

                  <span>
                    Outdoor:{" "}
                    {outdoor.length
                      ? Math.max(...outdoor).toFixed(1)
                      : "--"}{" "}
                    °C
                  </span>
                </div>
              </div>
            </div>
          )}
        </section>

        {!loading && !noData && (
          <section className="info-grid">
            <div className="info-card">
              <p>Average Temperature</p>

              <h3>
                {avgIndoor !== null
                  ? avgIndoor.toFixed(1)
                  : "--"}{" "}
                °C
              </h3>

              <small>Indoor</small>
            </div>

            <div className="info-card">
              <p>Maximum Temperature</p>

              <h3>
                {indoor.length
                  ? Math.max(...indoor).toFixed(1)
                  : "--"}{" "}
                °C
              </h3>

              <small>Indoor</small>
            </div>

            <div className="info-card">
              <p>Minimum Temperature</p>

              <h3>
                {indoor.length
                  ? Math.min(...indoor).toFixed(1)
                  : "--"}{" "}
                °C
              </h3>

              <small>Indoor</small>
            </div>

            <div className="info-card">
              <p>Average Humidity</p>

              <h3>
                {avgHumidity !== null
                  ? avgHumidity.toFixed(0)
                  : "--"}{" "}
                %
              </h3>

              <small>Indoor</small>
            </div>
          </section>
        )}

        <p className="record-count">
          {filtered.length} record(s) found for {range}.
        </p>
      </main>
    </div>
  );
}
