import { OpportunityCard } from "@/components/OpportunityCard";
import { SearchForm } from "@/components/SearchForm";
import { getOpportunities, getSyncRuns } from "@/lib/api";
import Link from "next/link";

const YEAR_OPTIONS = [2026, 2025, 2024, 2023];
const MONTH_OPTIONS = [
  { value: "1", label: "January" },
  { value: "2", label: "February" },
  { value: "3", label: "March" },
  { value: "4", label: "April" },
  { value: "5", label: "May" },
  { value: "6", label: "June" },
  { value: "7", label: "July" },
  { value: "8", label: "August" },
  { value: "9", label: "September" },
  { value: "10", label: "October" },
  { value: "11", label: "November" },
  { value: "12", label: "December" },
];

export default async function HomePage({
  searchParams,
}: {
  searchParams: Promise<{ source?: string; year?: string; month?: string }>;
}) {
  const params = await searchParams;
  const source = params.source === "nbs" ? "nbs" : "usd";
  const year = params.year ? Number(params.year) : undefined;
  const month = params.month ? Number(params.month) : undefined;
  const opportunities = await getOpportunities(6, source, year, month);
  const syncRuns = await getSyncRuns(4).catch(() => []);
  const selectedYear = year && Number.isFinite(year) ? String(year) : "";
  const selectedMonth = month && Number.isFinite(month) ? String(month) : "";
  const baseFilterParams = new URLSearchParams();
  if (selectedYear) {
    baseFilterParams.set("year", selectedYear);
  }
  if (selectedMonth) {
    baseFilterParams.set("month", selectedMonth);
  }
  const usdHref = `/?${new URLSearchParams({ source: "usd", ...Object.fromEntries(baseFilterParams.entries()) }).toString()}`;
  const nbsHref = `/?${new URLSearchParams({ source: "nbs", ...Object.fromEntries(baseFilterParams.entries()) }).toString()}`;

  return (
    <main className="page-shell">
      <section className="hero">
        <div className="eyebrow">AfCFTA-ready market intelligence</div>
        <h1>The export desk Nigerian SMBs were never given.</h1>
        <p>
          ExportIntel helps growing exporters spot high-demand markets, compare price direction,
          and move faster on opportunities in cashew, cocoa, hibiscus, sesame, and beyond.
        </p>
        <SearchForm />
        <form className="panel filter-panel" action="/" method="get">
          <input type="hidden" name="source" value={source} />
          <div className="filter-grid">
            <label>
              Year
              <select name="year" defaultValue={selectedYear}>
                <option value="">All years</option>
                {YEAR_OPTIONS.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Month
              <select name="month" defaultValue={selectedMonth}>
                <option value="">All months</option>
                {MONTH_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div className="hero-actions" style={{ marginTop: 14 }}>
            <button type="submit">Apply period</button>
            <Link className="button-secondary" href={`/?source=${source}`}>
              Clear filters
            </Link>
          </div>
        </form>
        <div className="hero-actions">
          <Link className={`inline-link ${source === "usd" ? "inline-link-active" : ""}`} href={usdHref}>
            USD analytics
          </Link>
          <Link className={`inline-link ${source === "nbs" ? "inline-link-active" : ""}`} href={nbsHref}>
            NBS bulletin
          </Link>
          <Link className="inline-link" href="/compliance">
            Open compliance center
          </Link>
          <Link className="inline-link" href="/buyers">
            Review verified buyers
          </Link>
          <Link className="inline-link" href="/freight">
            Plan freight routes
          </Link>
          <Link className="inline-link" href="/trade-finance">
            Match trade finance
          </Link>
          <Link className="inline-link" href="/watchlists">
            Save watchlists
          </Link>
          <Link className="inline-link" href="/nbs">
            Browse NBS records
          </Link>
        </div>
      </section>

      {syncRuns.length > 0 ? (
        <section className="panel" style={{ marginBottom: 24 }}>
          <div className="eyebrow">Sync Status</div>
          <h2>Latest ingestion runs</h2>
          <div className="list" style={{ marginTop: 10 }}>
            {syncRuns.map((run, index) => (
              <div className="list-item" key={`${run.source}-${run.started_at}-${index}`}>
                <strong>{run.source}</strong>: {run.status} with {run.records_processed.toLocaleString()} records.
                <div className="muted">Started {run.started_at} {run.finished_at ? `• Finished ${run.finished_at}` : ""}</div>
              </div>
            ))}
          </div>
        </section>
      ) : null}

      <section>
        <div className="section-title">
          <div>
            <div className="eyebrow">Opportunity Finder</div>
            <h2>{source === "nbs" ? "What the latest NBS bulletin is showing" : "Where Nigerian products are winning right now"}</h2>
          </div>
          <p className="muted">
            {source === "nbs"
              ? "NBS mode ranks bulletin rows without blending naira values into USD analytics."
              : "Built for a mobile-first MVP and ready for live trade feeds later."}
            {selectedYear || selectedMonth
              ? ` Filtered to ${selectedMonth ? `${MONTH_OPTIONS.find((item) => item.value === selectedMonth)?.label} ` : ""}${selectedYear || ""}.`
              : ""}
          </p>
        </div>
        <div className="grid opportunity-grid">
          {opportunities.length === 0 ? (
            <div className="panel">
              <p>No opportunities matched that period filter yet.</p>
              <p className="muted">Try clearing the month, switching source mode, or picking a year with imported data like 2024 or 2025.</p>
            </div>
          ) : (
            opportunities.map((opportunity, index) => (
              <OpportunityCard
                key={`${opportunity.hs_code}-${opportunity.target_country}-${opportunity.source}-${index}`}
                opportunity={opportunity}
              />
            ))
          )}
        </div>
      </section>

      <section className="two-up" style={{ marginTop: 24 }}>
        <div className="panel">
          <div className="eyebrow">MVP Focus</div>
          <h2>Answer one urgent question well</h2>
          <p className="muted">
            Which buyer markets are active for my product, what are they paying, and is demand
            improving?
          </p>
          <div className="list">
            <div className="list-item">Search product by HS code or plain language</div>
            <div className="list-item">Rank importer markets by demand score and growth</div>
            <div className="list-item">Show recent price direction with lightweight forecast</div>
          </div>
        </div>
        <div className="panel">
          <div className="eyebrow">Next Layer</div>
          <h2>Clear path to premium features</h2>
          <div className="list">
            <div className="list-item">UN Comtrade and NBS ingestion</div>
            <div className="list-item">Compliance center and buyer verification</div>
            <div className="list-item">WhatsApp delivery for low-dashboard users</div>
            <div className="list-item">Freight and trade finance integrations</div>
            <div className="list-item">Saved watchlists and lightweight alerts</div>
          </div>
        </div>
      </section>
    </main>
  );
}
