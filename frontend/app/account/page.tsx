import { AccountPanel } from "@/components/AccountPanel";

export default function AccountPage() {
  return (
    <main className="page-shell">
      <div className="eyebrow">Account</div>
      <h1>Set your active workspace identity</h1>
      <p className="muted" style={{ maxWidth: 760 }}>
        Use a lightweight profile so watchlists, alerts, and saved market lanes stay tied to a named
        user instead of a raw email string. This improves continuity, but it is not full secure login yet.
      </p>
      <AccountPanel />
    </main>
  );
}
