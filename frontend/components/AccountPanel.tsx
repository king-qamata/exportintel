"use client";

import { FormEvent, useEffect, useState } from "react";

import { createAccount, getAccount } from "@/lib/api";
import { clearActiveAccount, loadActiveAccount, saveActiveAccount } from "@/lib/account";
import type { UserAccount } from "@/lib/types";

export function AccountPanel() {
  const [account, setAccount] = useState<UserAccount | null>(null);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [role, setRole] = useState("");
  const [status, setStatus] = useState("Create or load an account to make watchlists feel personal.");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const active = loadActiveAccount();
    if (active) {
      setAccount(active);
      setFullName(active.full_name);
      setEmail(active.email);
      setCompanyName(active.company_name || "");
      setRole(active.role || "");
      setStatus(`Active account: ${active.email}`);
    }
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!fullName.trim() || !email.trim()) {
      setStatus("Name and email are required.");
      return;
    }

    setLoading(true);
    try {
      const nextAccount = await createAccount({
        full_name: fullName.trim(),
        email: email.trim().toLowerCase(),
        company_name: companyName.trim() || undefined,
        role: role.trim() || undefined,
      });
      saveActiveAccount(nextAccount);
      setAccount(nextAccount);
      setStatus(`Account saved for ${nextAccount.email}.`);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Failed to save account.");
    } finally {
      setLoading(false);
    }
  }

  async function handleLoadExisting() {
    if (!email.trim()) {
      setStatus("Enter an email to load an existing account.");
      return;
    }

    setLoading(true);
    try {
      const nextAccount = await getAccount(email.trim().toLowerCase());
      saveActiveAccount(nextAccount);
      setAccount(nextAccount);
      setFullName(nextAccount.full_name);
      setCompanyName(nextAccount.company_name || "");
      setRole(nextAccount.role || "");
      setStatus(`Loaded ${nextAccount.email}.`);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Failed to load account.");
    } finally {
      setLoading(false);
    }
  }

  function handleClear() {
    clearActiveAccount();
    setAccount(null);
    setStatus("Active account cleared from this browser.");
  }

  return (
    <section className="panel">
      <div className="eyebrow">Account</div>
      <h2>Give watchlists a home</h2>
      <p className="muted">
        This is a lightweight profile for the MVP, not full authentication. It stores your watchlists
        under a named account and remembers the active account in this browser.
      </p>

      <form className="stacked-form" onSubmit={handleSubmit} style={{ marginTop: 18 }}>
        <div className="watchlist-grid">
          <label>
            Full name
            <input value={fullName} onChange={(event) => setFullName(event.target.value)} placeholder="Amina Yusuf" />
          </label>
          <label>
            Email
            <input value={email} onChange={(event) => setEmail(event.target.value)} placeholder="amina@example.com" type="email" />
          </label>
        </div>
        <div className="watchlist-grid">
          <label>
            Company
            <input value={companyName} onChange={(event) => setCompanyName(event.target.value)} placeholder="Lagos Export House" />
          </label>
          <label>
            Role
            <input value={role} onChange={(event) => setRole(event.target.value)} placeholder="Exporter or trade analyst" />
          </label>
        </div>
        <div className="hero-actions">
          <button type="submit" disabled={loading}>{loading ? "Working..." : "Save account"}</button>
          <button type="button" className="button-secondary" onClick={() => void handleLoadExisting()} disabled={loading}>
            Load existing
          </button>
          <button type="button" className="button-secondary" onClick={handleClear}>
            Clear active account
          </button>
        </div>
      </form>

      <p className="muted" style={{ marginTop: 12 }}>{status}</p>

      {account ? (
        <div className="account-summary">
          <div className="badge">watchlists {account.watchlist_count}</div>
          <h3>{account.full_name}</h3>
          <p className="muted">{account.email}</p>
          {account.company_name ? <p>{account.company_name}</p> : null}
          {account.role ? <p className="muted">{account.role}</p> : null}
        </div>
      ) : null}
    </section>
  );
}
