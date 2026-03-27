"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { loadActiveAccount } from "@/lib/account";
import type { UserAccount } from "@/lib/types";

const NAV_ITEMS = [
  { href: "/", label: "Dashboard" },
  { href: "/buyers", label: "Buyers" },
  { href: "/compliance", label: "Compliance" },
  { href: "/freight", label: "Freight" },
  { href: "/trade-finance", label: "Finance" },
  { href: "/watchlists", label: "Watchlists" },
  { href: "/nbs", label: "NBS" },
  { href: "/account", label: "Account" },
];

export function AppHeader() {
  const pathname = usePathname();
  const [account, setAccount] = useState<UserAccount | null>(null);

  useEffect(() => {
    const updateAccount = () => setAccount(loadActiveAccount());
    updateAccount();
    window.addEventListener("exportintel-account-changed", updateAccount);
    return () => window.removeEventListener("exportintel-account-changed", updateAccount);
  }, []);

  return (
    <header className="app-header-shell">
      <div className="app-header">
        <Link className="brand-lockup" href="/">
          <span className="brand-mark">ExportIntel</span>
          <span className="brand-subtitle">Trade desk for Nigerian exporters</span>
        </Link>
        <nav className="app-nav" aria-label="Primary">
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
            return (
              <Link
                key={item.href}
                className={`app-nav-link ${active ? "app-nav-link-active" : ""}`}
                href={item.href}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="account-chip">
          {account ? (
            <Link className="inline-link" href="/account">
              {account.full_name.split(" ")[0]} · {account.watchlist_count} watchlists
            </Link>
          ) : (
            <Link className="inline-link" href="/account">
              Set account
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
