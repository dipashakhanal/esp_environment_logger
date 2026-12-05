import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Environmental Monitoring System",
  description: "Indoor and outdoor environmental monitoring",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
