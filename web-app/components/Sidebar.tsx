"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const navigation = [
  { name: "Dashboard", href: "/" },
  { name: "Analytics", href: "/analytics" },
  { name: "History", href: "/history" },
  { name: "Weather", href: "/weather" },
  { name: "Device Setup", href: "/device-setup" },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-icon">🌿</div>
        <div>
          <strong>ENVIRONMENT</strong>
          <br />
          <strong>MONITOR</strong>
        </div>
      </div>

      <nav>
        {navigation.map((item) => {
          const active =
            item.href === "/"
              ? pathname === "/"
              : pathname === item.href ||
                pathname.startsWith(item.href + "/");

          return (
            <Link
              key={item.href}
              href={item.href}
              className={active ? "nav-active" : "nav-inactive"}
              aria-current={active ? "page" : undefined}
              style={{
                backgroundColor: active ? "#eaf2ed" : "transparent",
                color: active ? "#203a2e" : "#eaf2ed",
              }}
            >
              {item.name}
            </Link>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        Environmental Monitoring System
      </div>
    </aside>
  );
}
