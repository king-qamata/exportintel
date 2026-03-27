"use client";

import { FormEvent, useEffect, useState } from "react";

import { createWatchlist, deleteWatchlist, getWatchlistAlerts, getWatchlists } from "@/lib/api";
import { loadActiveAccount, saveActiveAccount } from "@/lib/account";
import type { UserAccount, WatchlistAlert, WatchlistItem } from "@/lib/types";

type WatchlistDeskProps = {
  initialEmail?: string;
  initialHsCode?: string;
  initialCountryCode?: string;
  initialSourceMode?: string;
};

export function WatchlistDesk({
  initialEmail = "",
  initialHsCode = "",
  initialCountryCode = "",
  initialSourceMode = "usd",
}: WatchlistDeskProps) {
  const [email, setEmail] = useState(initialEmail);
  const [account, setAccount] = useState<UserAccount | null>(null);
  const [hsCode, setHsCode] = useState(initialHsCode);
  const [countryCode, setCountryCode] = useState(initialCountryCode);
  const [sourceMode, setSourceMode] = useState(initialSourceMode === "nbs" ? "nbs" : "usd");
  const [note, setNote] = useState("");
  const [watchlists, setWatchlists] = useState<WatchlistItem[]>([]);
  const [alerts, setAlerts] = useState<WatchlistAlert[]>([]);
  const [status, setStatus] = useState("Enter an email to load saved watchlists.");
  const [loading, setLoading] = useState(false);

  async function load(emailValue: string) {
    const normalizedEmail = emailValue.trim().toLowerCase();
    if (!normalizedEmail) {
      setWatchlists([]);
      setAlerts([]);
      setStatus("Enter an email to load saved watchlists.");
      return;
    }

    setLoading(true);
    try {
      const [nextWatchlists, nextAlerts] = await Promise.all([
        getWatchlists(normalizedEmail),
        getWatchlistAlerts(normalizedEmail),
      ]);
      setWatchlists(nextWatchlists);
      setAlerts(nextAlerts);
      const activeAccount = loadActiveAccount();
      if (activeAccount && activeAccount.email === normalizedEmail) {
        const nextAccount = { ...activeAccount, watchlist_count: nextWatchlists.length };
        setAccount(nextAccount);
        saveActiveAccount(nextAccount);
      }
      setStatus(nextWatchlists.length > 0 ? "Watchlists loaded." : "No watchlists saved for this email yet.");
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Failed to load watchlists.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const updateFromActiveAccount = () => {
      const active = loadActiveAccount();
      if (active) {
        setAccount(active);
        setEmail(active.email);
        void load(active.email);
        return;
      }

      setAccount(null);
      if (initialEmail) {
        setEmail(initialEmail);
        void load(initialEmail);
      } else {
        setEmail("");
        setWatchlists([]);
        setAlerts([]);
        setStatus("Enter an email to load saved watchlists.");
      }
    };

    updateFromActiveAccount();
    window.addEventListener("exportintel-account-changed", updateFromActiveAccount);
    return () => window.removeEventListener("exportintel-account-changed", updateFromActiveAccount);
  }, [initialEmail]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!email.trim() || !hsCode.trim()) {
      setStatus("Email and HS code are required.");
      return;
    }

    setLoading(true);
    try {
      await createWatchlist({
        watcher_email: email.trim().toLowerCase(),
        hs_code: hsCode.trim(),
        country_code: countryCode.trim() || undefined,
        source_mode: sourceMode,
        note: note.trim(),
      });
      setNote("");
      setStatus("Watchlist saved.");
      await load(email);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Failed to save watchlist.");
      setLoading(false);
    }
  }

  async function handleDelete(id: number) {
    if (!email.trim()) {
      return;
    }
    setLoading(true);
    try {
      await deleteWatchlist(id, email.trim().toLowerCase());
      setStatus("Watchlist removed.");
      await load(email);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Failed to delete watchlist.");
      setLoading(false);
    }
  }

  return (
    <div className="watchlist-shell">
      <section className="panel">
        <div className="eyebrow">Watchlist Desk</div>
        <h2>Save a commodity lane to revisit later</h2>
        {account ? (
          <p className="muted">
            Active account: <strong>{account.full_name}</strong> · {account.email}
          </p>
        ) : (
          <p className="muted">
            No active account selected yet. You can still use an email directly, but the better flow is to set an account first.
          </p>
        )}
        <form className="stacked-form" onSubmit={handleSubmit}>
          <label>
            Watchlist email
            <input
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
              type="email"
            />
          </label>
          <div className="watchlist-grid">
            <label>
              HS code
              <input value={hsCode} onChange={(event) => setHsCode(event.target.value)} placeholder="180100" />
            </label>
            <label>
              Buyer market
              <input value={countryCode} onChange={(event) => setCountryCode(event.target.value.toUpperCase())} placeholder="NL or leave blank" />
            </label>
          </div>
          <div className="watchlist-grid">
            <label>
              Source mode
              <select value={sourceMode} onChange={(event) => setSourceMode(event.target.value)}>
                <option value="usd">USD analytics</option>
                <option value="nbs">NBS bulletin</option>
              </select>
            </label>
            <label>
              Note
              <input value={note} onChange={(event) => setNote(event.target.value)} placeholder="Why this market matters" />
            </label>
          </div>
          <div className="hero-actions">
            <button type="submit" disabled={loading}>{loading ? "Working..." : "Save watchlist"}</button>
            <button type="button" className="button-secondary" onClick={() => void load(email)} disabled={loading}>
              Refresh alerts
            </button>
            <a className="inline-link" href="/account">
              Manage account
            </a>
          </div>
        </form>
        <p className="muted" style={{ marginTop: 12 }}>{status}</p>
      </section>

      <section className="two-up" style={{ marginTop: 24 }}>
        <div className="panel">
          <div className="eyebrow">Saved Lanes</div>
          <h2>What you are tracking</h2>
          <div className="list">
            {watchlists.length === 0 ? (
              <div className="list-item">No saved watchlists yet.</div>
            ) : (
              watchlists.map((item) => (
                <div className="list-item" key={item.id}>
                  <div className="importer-row">
                    <div>
                      <strong>{item.product_name}</strong> · HS {item.hs_code}
                      <div className="muted">{item.country} · {item.source_mode.toUpperCase()} · {item.alert_count} alert(s)</div>
                      {item.note ? <div className="muted">{item.note}</div> : null}
                    </div>
                    <div className="importer-actions">
                      <button type="button" className="button-secondary" onClick={() => void handleDelete(item.id)}>
                        Remove
                      </button>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="panel">
          <div className="eyebrow">Alert Feed</div>
          <h2>What needs attention</h2>
          <div className="list">
            {alerts.length === 0 ? (
              <div className="list-item">No alerts yet. Save a watchlist to generate a feed.</div>
            ) : (
              alerts.map((alert, index) => (
                <div className="list-item" key={`${alert.watchlist_id}-${alert.title}-${index}`}>
                  <div className={`badge ${alert.severity === "warn" ? "badge-warn" : ""}`}>{alert.severity}</div>
                  <div style={{ marginTop: 10 }}>
                    <strong>{alert.title}</strong>
                    <div className="muted">{alert.product_name} · {alert.country} · {alert.source_mode.toUpperCase()}</div>
                    <p>{alert.message}</p>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
