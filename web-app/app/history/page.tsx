"use client";

import { useEffect, useMemo, useState } from "react";

import Sidebar from "@/components/Sidebar";
import type { EnvironmentReading } from "@/types/environment";

import {
  displayTimestamp,
  filterRows,
  loadEnvironmentData,
  type TimeRange,
} from "@/services/environmentalData";

export default function HistoryPage() {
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
            : "Could not load environmental records."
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

  const displayRows = [...filtered]
    .slice(-100)
    .reverse();

  return (
    <div className="app-shell">
      <Sidebar />

      <main className="main-content">
        <header className="page-header">
          <div>
            <h1>History</h1>

            <p>
              Historical environmental sensor records
            </p>
          </div>
        </header>

        <section className="content-card">
          <div className="history-toolbar">
            <div>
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

            <strong>
              {filtered.length} record(s)
            </strong>
          </div>

          {error && (
            <div className="error-message">
              {error}
            </div>
          )}

          {loading ? (
            <div className="empty-state">
              Loading environmental records...
            </div>
          ) : displayRows.length === 0 ? (
            <div className="empty-state">
              <h2>
                No records for {range}
              </h2>

              <p>
                No environmental records exist inside
                this selected time range.
              </p>
            </div>
          ) : (
            <div className="table-wrapper">
              <table className="history-table">
                <thead>
                  <tr>
                    <th>Timestamp</th>
                    <th>Indoor °C</th>
                    <th>Indoor RH</th>
                    <th>Outdoor °C</th>
                    <th>Outdoor RH</th>
                    <th>Status</th>
                  </tr>
                </thead>

                <tbody>
                  {displayRows.map((row, index) => (
                    <tr
                      key={`${row.timestamp}-${index}`}
                    >
                      <td>
                        {displayTimestamp(
                          row.timestamp
                        )}
                      </td>

                      <td>
                        {row.indoor_temperature ?? ""}
                      </td>

                      <td>
                        {row.indoor_humidity ?? ""}
                      </td>

                      <td>
                        {row.outdoor_temperature ?? ""}
                      </td>

                      <td>
                        {row.outdoor_humidity ?? ""}
                      </td>

                      <td>
                        {row.outdoor_status ?? ""}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
