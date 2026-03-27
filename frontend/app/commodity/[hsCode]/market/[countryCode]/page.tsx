import Link from "next/link";

import { getImporterMarketSummary } from "@/lib/api";

export default async function ImporterMarketPage({
  params,
  searchParams,
}: {
  params: Promise<{ hsCode: string; countryCode: string }>;
  searchParams: Promise<{ source?: string }>;
}) {
  const { hsCode, countryCode } = await params;
  const query = await searchParams;
  const source = query.source === "nbs" ? "nbs" : "usd";
  let summary = null;

  try {
    summary = await getImporterMarketSummary(hsCode, countryCode, source);
  } catch {
    summary = null;
  }

  if (!summary) {
    return (
      <main className="page-shell">
        <div className="eyebrow">Importer Market</div>
        <h1>Market summary unavailable</h1>
        <p className="muted">
          We do not have a drilldown summary for HS {hsCode} in {countryCode} under {source.toUpperCase()} mode yet.
          Try the buyer desk, compliance center, or switch source mode from the commodity page.
        </p>

        <section className="two-up" style={{ marginTop: 24 }}>
          <div className="panel">
            <h2>Next actions</h2>
            <div className="list">
              <div className="list-item"><Link href={`/commodity/${hsCode}?source=${source}`}>Return to commodity view</Link></div>
              <div className="list-item"><Link href={`/buyers?hs_code=${hsCode}&country=${countryCode}`}>Review buyers in this market</Link></div>
              <div className="list-item"><Link href={`/compliance?hs_code=${hsCode}&destination=${countryCode}`}>Check route compliance</Link></div>
              <div className="list-item"><Link href={`/freight?hs_code=${hsCode}&destination=${countryCode}`}>Compare freight options</Link></div>
              <div className="list-item"><Link href={`/watchlists?hs_code=${hsCode}&country=${countryCode}&source=${source}`}>Save this market to watchlist</Link></div>
            </div>
          </div>
        </section>
      </main>
    );
  }

  return (
    <main className="page-shell">
      <div className="eyebrow">Importer Market</div>
      <h1>
        {summary.country} for {summary.product_name}
      </h1>
      <p className="muted">{summary.advisory}</p>

      <section className="two-up" style={{ marginTop: 24 }}>
        <div className="panel">
          <h2>Market snapshot</h2>
          <div className="list">
            <div className="list-item"><strong>Source mode</strong>: {summary.source_mode.toUpperCase()}</div>
            <div className="list-item"><strong>Total trade value</strong>: {summary.trade_currency} {summary.total_trade_value.toLocaleString()}</div>
            <div className="list-item">
              <strong>Average unit price</strong>:{" "}
              {summary.avg_unit_price > 0
                ? `${summary.trade_currency === "USD" ? "$" : `${summary.trade_currency} `}${summary.avg_unit_price.toLocaleString()}`
                : "Unavailable from current records"}
            </div>
            <div className="list-item"><strong>Recent periods</strong>: {summary.recent_periods.join(", ")}</div>
          </div>
        </div>
        <div className="panel">
          <h2>Actions</h2>
          <div className="list">
            <div className="list-item"><Link href={`/buyers?hs_code=${summary.hs_code}&country=${summary.country_code}`}>Review buyers in this market</Link></div>
            <div className="list-item"><Link href={`/compliance?hs_code=${summary.hs_code}&destination=${summary.country_code}`}>Check route compliance</Link></div>
            <div className="list-item"><Link href={`/freight?hs_code=${summary.hs_code}&destination=${summary.country_code}`}>Compare freight options</Link></div>
            <div className="list-item"><Link href={`/trade-finance?hs_code=${summary.hs_code}&country=${summary.country_code}`}>See finance options</Link></div>
            <div className="list-item"><Link href={`/watchlists?hs_code=${summary.hs_code}&country=${summary.country_code}&source=${summary.source_mode}`}>Save this market to watchlist</Link></div>
          </div>
        </div>
      </section>
    </main>
  );
}
