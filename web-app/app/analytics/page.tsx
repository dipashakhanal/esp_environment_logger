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

import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer,
  PieChart, Pie, Cell,
} from "recharts";

function average(values: number[]) {
  return values.length
    ? values.reduce((a, b) => a + b, 0) / values.length
    : null;
}

function format(value: number | null) {
  return value === null ? "--" : value.toFixed(1);
}

export default function AnalyticsPage() {
  const [rows, setRows] = useState<EnvironmentReading[]>([]);
  const [range, setRange] = useState<TimeRange>("Today");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    loadEnvironmentData()
      .then(setRows)
      .catch((err) => setError(
        err instanceof Error ? err.message : "Unable to load data."
      ))
      .finally(() => setLoading(false));
  }, []);

  const filtered = useMemo(
    () => filterRows(rows, range),
    [rows, range]
  );

  const indoor = numericValues(filtered, "indoor_temperature");
  const outdoor = numericValues(filtered, "outdoor_temperature");
  const humidity = numericValues(filtered, "indoor_humidity");

  const barData = [
    {
      name: "Minimum",
      Indoor: indoor.length ? Math.min(...indoor) : null,
      Outdoor: outdoor.length ? Math.min(...outdoor) : null,
    },
    {
      name: "Average",
      Indoor: average(indoor),
      Outdoor: average(outdoor),
    },
    {
      name: "Maximum",
      Indoor: indoor.length ? Math.max(...indoor) : null,
      Outdoor: outdoor.length ? Math.max(...outdoor) : null,
    },
  ];

  const pieData = [
    { name: "Indoor", value: indoor.length, color: "#34785c" },
    { name: "Outdoor", value: outdoor.length, color: "#e5a548" },
  ].filter(item => item.value > 0);

  return (
    <div className="app-shell">
      <Sidebar />

      <main className="main-content">
        <header className="page-header">
          <div>
            <h1>Environmental Analytics</h1>
            <p>Monitor, compare and understand environmental conditions.</p>
          </div>
        </header>

        <section className="content-card" style={{
          background: "white", padding: 24, borderRadius: 16
        }}>
          <strong>Time Range</strong>
          <select
            value={range}
            onChange={e => setRange(e.target.value as TimeRange)}
            style={{
              marginLeft: 16, padding: 10,
              borderRadius: 8, border: "1px solid #ccd8d0"
            }}
          >
            <option value="Today">Today</option>
            <option value="Last 7 Days">Last 7 Days</option>
            <option value="Last 30 Days">Last 30 Days</option>
          </select>
        </section>

        {error ? (
          <p>{error}</p>
        ) : loading ? (
          <p>Loading environmental data...</p>
        ) : (
          <>
            <section className="info-grid" style={{ marginTop: 24 }}>
              <div className="info-card">
                <p>Average Indoor Temperature</p>
                <h3>{format(average(indoor))} °C</h3>
              </div>

              <div className="info-card">
                <p>Average Outdoor Temperature</p>
                <h3>{format(average(outdoor))} °C</h3>
              </div>

              <div className="info-card">
                <p>Average Indoor Humidity</p>
                <h3>{format(average(humidity))} %</h3>
              </div>

              <div className="info-card">
                <p>Total Environmental Records</p>
                <h3>{filtered.length}</h3>
              </div>
            </section>

            {pieData.length > 0 ? (
              <section style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 340px), 1fr))",
                gap: 24, marginTop: 24
              }}>

                <div style={{
                  background: "white", padding: 24,
                  borderRadius: 16, minWidth: 0,
                  border: "1px solid #e1e7e3"
                }}>
                  <h2>Temperature Comparison</h2>
                  <p>Minimum, average and maximum temperatures</p>

                  <div style={{ width: "100%", height: 340 }}>
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={barData}>
                        <CartesianGrid strokeDasharray="3 3" vertical={false} />
                        <XAxis dataKey="name" />
                        <YAxis unit="°C" />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="Indoor" fill="#34785c" radius={[6,6,0,0]} />
                        <Bar dataKey="Outdoor" fill="#e5a548" radius={[6,6,0,0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div style={{
                  background: "white", padding: 24,
                  borderRadius: 16, minWidth: 0,
                  border: "1px solid #e1e7e3"
                }}>
                  <h2>Sensor Reading Distribution</h2>
                  <p>Indoor versus outdoor temperature measurements</p>

                  <div style={{ width: "100%", height: 340 }}>
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={pieData}
                          dataKey="value"
                          nameKey="name"
                          innerRadius="45%"
                          outerRadius="75%"
                          paddingAngle={3}
                          label
                        >
                          {pieData.map(item => (
                            <Cell key={item.name} fill={item.color} />
                          ))}
                        </Pie>
                        <Tooltip />
                        <Legend />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </div>

              </section>
            ) : (
              <p>No temperature readings for the selected time range.</p>
            )}

            <p className="record-count" style={{ marginTop: 24 }}>
              {filtered.length} record(s) found for {range}.
            </p>
          </>
        )}
      </main>
    </div>
  );
}
