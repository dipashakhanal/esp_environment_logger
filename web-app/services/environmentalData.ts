import type { EnvironmentReading } from "@/types/environment";

export type TimeRange =
  | "Today"
  | "Last 7 Days"
  | "Last 30 Days";

export const STALE_AFTER_MINUTES = 45;

export async function loadEnvironmentData(): Promise<
  EnvironmentReading[]
> {
  const response = await fetch("/api/environment", {
    cache: "no-store",
  });

  const payload = await response.json();

  if (!response.ok) {
    throw new Error(
      payload.error || "Could not load environmental data."
    );
  }

  return Array.isArray(payload.rows)
    ? payload.rows
    : [];
}

export function parseTimestamp(
  value: string | null | undefined
): Date | null {
  if (!value) {
    return null;
  }

  const text = String(value).trim();

  const match = text.match(
    /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?/
  );

  if (match) {
    return new Date(
      Number(match[1]),
      Number(match[2]) - 1,
      Number(match[3]),
      Number(match[4]),
      Number(match[5]),
      Number(match[6] || 0)
    );
  }

  const parsed = new Date(text);

  return Number.isNaN(parsed.getTime())
    ? null
    : parsed;
}

export function latestTimestamp(
  rows: EnvironmentReading[]
): Date | null {
  let latest: Date | null = null;

  for (const row of rows) {
    const time = parseTimestamp(row.timestamp);

    if (
      time &&
      (!latest || time.getTime() > latest.getTime())
    ) {
      latest = time;
    }
  }

  return latest;
}

export function sensorStatus(
  rows: EnvironmentReading[]
) {
  const timestamp = latestTimestamp(rows);

  if (!timestamp) {
    return {
      online: false,
      text: "NO SENSOR DATA",
      detail: "No valid sensor records found.",
      timestamp: null,
    };
  }

  const ageMinutes = Math.max(
    0,
    (Date.now() - timestamp.getTime()) / 60000
  );

  if (ageMinutes <= STALE_AFTER_MINUTES) {
    return {
      online: true,
      text: "SENSOR ONLINE",
      detail: "Recent sensor data is available.",
      timestamp,
    };
  }

  const detail =
    ageMinutes >= 1440
      ? `Last reading was about ${(ageMinutes / 1440).toFixed(1)} day(s) ago.`
      : `Last reading was about ${Math.round(ageMinutes)} minute(s) ago.`;

  return {
    online: false,
    text: "SENSOR OFFLINE / DATA STALE",
    detail,
    timestamp,
  };
}

export function latestValue(
  rows: EnvironmentReading[],
  key: keyof EnvironmentReading
) {
  for (let i = rows.length - 1; i >= 0; i--) {
    const value = rows[i][key];

    if (
      value !== null &&
      value !== undefined &&
      value !== ""
    ) {
      return value;
    }
  }

  return null;
}

export function numericValues(
  rows: EnvironmentReading[],
  key: keyof EnvironmentReading
): number[] {
  return rows
    .map((row) => Number(row[key]))
    .filter((value) => Number.isFinite(value));
}

export function filterRows(
  rows: EnvironmentReading[],
  range: TimeRange
): EnvironmentReading[] {
  const now = new Date();

  if (range === "Today") {
    return rows.filter((row) => {
      const timestamp = parseTimestamp(row.timestamp);

      return (
        timestamp !== null &&
        timestamp.getFullYear() === now.getFullYear() &&
        timestamp.getMonth() === now.getMonth() &&
        timestamp.getDate() === now.getDate()
      );
    });
  }

  const days =
    range === "Last 7 Days"
      ? 7
      : 30;

  const start = new Date(
    now.getTime() -
      days * 24 * 60 * 60 * 1000
  );

  return rows.filter((row) => {
    const timestamp = parseTimestamp(row.timestamp);

    return (
      timestamp !== null &&
      timestamp >= start &&
      timestamp <= now
    );
  });
}

export function displayNumber(
  value: unknown,
  suffix = "",
  decimals = 1
) {
  const number = Number(value);

  if (!Number.isFinite(number)) {
    return "--";
  }

  return `${number.toFixed(decimals)}${suffix}`;
}

export function displayTimestamp(
  value: Date | string | null
) {
  const date =
    value instanceof Date
      ? value
      : parseTimestamp(value || "");

  if (!date) {
    return "--";
  }

  return date.toLocaleString();
}
