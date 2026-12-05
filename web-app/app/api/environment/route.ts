import { NextResponse } from "next/server";

export async function GET() {
  const url = process.env.GOOGLE_APPS_SCRIPT_URL;

  if (!url) {
    return NextResponse.json(
      {
        error: "Google Apps Script URL is not configured.",
        rows: [],
      },
      { status: 500 }
    );
  }

  try {
    const response = await fetch(url, {
      cache: "no-store",
    });

    if (!response.ok) {
      throw new Error(
        `Google Apps Script returned HTTP ${response.status}`
      );
    }

    const payload = await response.json();

    let rows: unknown[] = [];

    if (Array.isArray(payload)) {
      rows = payload;
    } else if (
      payload &&
      typeof payload === "object"
    ) {
      const objectPayload = payload as {
        rows?: unknown[];
        data?: unknown[];
        records?: unknown[];
      };

      if (Array.isArray(objectPayload.rows)) {
        rows = objectPayload.rows;
      } else if (Array.isArray(objectPayload.data)) {
        rows = objectPayload.data;
      } else if (Array.isArray(objectPayload.records)) {
        rows = objectPayload.records;
      }
    }

    return NextResponse.json({
      rows,
      count: rows.length,
    });
  } catch (error) {
    console.error(error);

    return NextResponse.json(
      {
        error:
          error instanceof Error
            ? error.message
            : "Could not load environmental data.",
        rows: [],
      },
      { status: 500 }
    );
  }
}
