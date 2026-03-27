import Link from "next/link";

import { PriceChart } from "@/components/PriceChart";
import { getCommodityInsights } from "@/lib/api";

export default async function CommodityPage({
  params,
  searchParams,
}: {
  params: Promise<{ hsCode: string }>;
  searchParams: Promise<{ source?: string }>;
}) {
  const { hsCode } = await params;
  const query = await searchParams;
  const source = query.source === "nbs" ? "nbs" : "usd";
  const insights = await getCommodityInsights(hsCode, source);

  return (
    <main className="page-shell">
      <div className="eyebrow">{insights.category}</div>
      <h1>{insights.product_name}</h1>
      <p className="muted">HS {insights.hs_code}</p>
      <div className="hero-actions" style={{ marginTop: 12 }}>
        <Link className={`inline-link ${source === "usd" ? "inline-link-active" : ""}`} href={`/commodity/${insights.hs_code}?source=usd`}>
          USD analytics
        </Link>
        <Link className={`inline-link ${source === "nbs" ? "inline-link-active" : ""}`} href={`/commodity/${insights.hs_code}?source=nbs`}>
          NBS bulletin
        </Link>
        <Link className="inline-link" href={`/watchlists?hs_code=${insights.hs_code}&source=${source}`}>
          Save to watchlist
        </Link>
      </div>

      <section className="two-up" style={{ marginTop: 24 }}>
        <div className="panel">
          <h2>{source === "usd" ? "Price direction" : "Bulletin view"}</h2>
          {source === "usd" ? (
            insights.price_history.length > 0 ? (
              <PriceChart history={insights.price_history} forecast={insights.forecast} />
            ) : (
              <div className="list">
                <div className="list-item">
                  No local price history is available yet for this commodity in the USD analytics layer.
                </div>
                <div className="list-item">
                  Trade rows are still available below, so you can review top importer markets and recent source freshness.
                </div>
                <div className="list-item">
                  Add market price observations later if you want this panel to show historical direction and forecast.
                </div>
              </div>
            )
          ) : (
            <div className="list">
              <div className="list-item">NBS mode focuses on bulletin trade records rather than price forecasting.</div>
              <div className="list-item">Use the importer market links below to navigate by destination.</div>
            </div>
          )}
        </div>
        <div className="panel">
          <h2>Market signals</h2>
          <div className="list">
            {Object.entries(insights.market_analysis).map(([key, value]) => (
              <div className="list-item" key={key}>
                <strong>{key.replaceAll("_", " ")}</strong>: {String(value)}
              </div>
            ))}
          </div>
        </div>
      </section>

      <section style={{ marginTop: 24 }}>
        <div className="panel">
          <h2>Top importers</h2>
          <div className="list">
            {insights.top_importers.map((item) => (
              <div className="list-item" key={item.country}>
                {item.actionable ? (
                  <div className="importer-row">
                    <div>
                      <strong>{item.country}</strong> bought {source === "nbs" ? "NGN " : "$"}{item.total_trade_value_usd.toLocaleString()} at an average of {item.avg_price_usd > 0 ? `${source === "nbs" ? "NGN " : "$"}${item.avg_price_usd.toLocaleString()}` : "unavailable"}.
                    </div>
                    <div className="importer-actions">
                      <Link href={`/commodity/${insights.hs_code}/market/${item.country_code}?source=${source}`}>market</Link>
                      <Link href={`/buyers?hs_code=${insights.hs_code}&country=${item.country_code}`}>buyers</Link>
                      <Link href={`/compliance?hs_code=${insights.hs_code}&destination=${item.country_code}`}>compliance</Link>
                      <Link href={`/freight?hs_code=${insights.hs_code}&destination=${item.country_code}`}>freight</Link>
                      <Link href={`/watchlists?hs_code=${insights.hs_code}&country=${item.country_code}&source=${source}`}>watch</Link>
                    </div>
                  </div>
                ) : (
                  <strong>{item.country}</strong>
                )} {!item.actionable ? ` bought ${source === "nbs" ? "NGN " : "$"}${item.total_trade_value_usd.toLocaleString()} at an average of ${item.avg_price_usd > 0 ? `${source === "nbs" ? "NGN " : "$"}${item.avg_price_usd.toLocaleString()}` : "unavailable"}.` : ""}
              </div>
            ))}
          </div>
        </div>
      </section>

      <section style={{ marginTop: 24 }}>
        <div className="panel">
          <h2>Data freshness</h2>
          <div className="list">
            {insights.freshness.map((item) => (
              <div className="list-item" key={`${item.source}-${item.trade_currency}`}>
                <strong>{item.source}</strong>: latest period {item.latest_period}, currency {item.trade_currency}, ingested {item.last_ingested_at ?? "unknown"}.
              </div>
            ))}
          </div>
        </div>
      </section>

      {source === "usd" && insights.price_history.length === 0 ? (
        <section style={{ marginTop: 24 }}>
          <div className="panel">
            <div className="eyebrow">Next Best Signal</div>
            <h2>Use trade flows while price coverage catches up</h2>
            <div className="list">
              <div className="list-item">Check importer markets below to see where Nigerian shipments are landing.</div>
              <div className="list-item">Open the market drilldown to review country-specific trade value and buyer actions.</div>
              <div className="list-item">Use watchlists to keep tracking this HS code until price observations are added.</div>
            </div>
          </div>
        </section>
      ) : null}

      <section className="two-up" style={{ marginTop: 24 }}>
        <Link className="panel" href={`/compliance?hs_code=${insights.hs_code}&destination=DE`}>
          <div className="eyebrow">Compliance Center</div>
          <h2>Check route requirements</h2>
          <p className="muted">
            Start this commodity in the compliance desk and review paperwork before shipment.
          </p>
        </Link>
        <Link className="panel" href={`/buyers?hs_code=${insights.hs_code}`}>
          <div className="eyebrow">Buyer Verification</div>
          <h2>Screen example buyers</h2>
          <p className="muted">
            Review seed-backed buyer profiles, status notes, and minimum order sizes.
          </p>
        </Link>
      </section>

      <section className="two-up" style={{ marginTop: 24 }}>
        <Link className="panel" href={`/freight?hs_code=${insights.hs_code}&destination=DE`}>
          <div className="eyebrow">Freight Desk</div>
          <h2>Compare route options</h2>
          <p className="muted">
            Review seeded route cost and transit-time guidance before you quote delivery terms.
          </p>
        </Link>
        <Link className="panel" href={`/trade-finance?hs_code=${insights.hs_code}`}>
          <div className="eyebrow">Trade Finance</div>
          <h2>Check funding options</h2>
          <p className="muted">
            See indicative export finance products for this commodity and potential buyer corridor.
          </p>
        </Link>
      </section>
    </main>
  );
}
