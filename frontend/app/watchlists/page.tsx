import { AccountPanel } from "@/components/AccountPanel";
import { WatchlistDesk } from "@/components/WatchlistDesk";

export default async function WatchlistsPage({
  searchParams,
}: {
  searchParams: Promise<{ email?: string; hs_code?: string; country?: string; source?: string }>;
}) {
  const params = await searchParams;

  return (
    <main className="page-shell">
      <div className="eyebrow">Watchlists</div>
      <h1>Track markets you want to come back to</h1>
      <p className="muted" style={{ maxWidth: 760 }}>
        Watchlists now work best with a lightweight account profile, so saved lanes, alerts, and browser
        continuity all point back to the same person.
      </p>
      <AccountPanel />
      <WatchlistDesk
        initialEmail={params.email}
        initialHsCode={params.hs_code}
        initialCountryCode={params.country}
        initialSourceMode={params.source}
      />
    </main>
  );
}
