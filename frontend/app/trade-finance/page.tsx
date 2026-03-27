import { getTradeFinance } from "@/lib/api";

export default async function TradeFinancePage({
  searchParams,
}: {
  searchParams: Promise<{ hs_code?: string; country?: string }>;
}) {
  const params = await searchParams;
  const hsCode = params.hs_code?.trim() || "";
  const country = params.country?.trim().toUpperCase() || "";
  const offers = await getTradeFinance(hsCode || undefined, country || undefined).catch(() => []);

  return (
    <main className="page-shell">
      <div className="eyebrow">Trade Finance</div>
      <h1>Match export orders to funding options</h1>
      <p className="muted">
        Review seeded lender-style offers by product and destination so exporters can plan working
        capital before they commit to a shipment.
      </p>
      <div className="hero-actions" style={{ marginTop: 16 }}>
        <a className="inline-link" href="/buyers">
          Review buyers
        </a>
        <a className="inline-link" href="/freight">
          Compare freight
        </a>
        <a className="inline-link" href="/watchlists">
          Open watchlists
        </a>
      </div>

      <form className="panel stacked-form" action="/trade-finance" method="get" style={{ marginTop: 24 }}>
        <label>
          Product HS code
          <input name="hs_code" defaultValue={hsCode} placeholder="080131" />
        </label>
        <label>
          Destination country code
          <input name="country" defaultValue={country} placeholder="VN" />
        </label>
        <button type="submit">Find finance</button>
      </form>

      <section className="grid" style={{ marginTop: 24 }}>
        {offers.length === 0 ? (
          <div className="panel">
            <p>No finance offers matched yet. Try `080131` and `VN`, or clear the filters.</p>
          </div>
        ) : (
          offers.map((offer) => (
            <div className="card" key={`${offer.lender_name}-${offer.product_name}`}>
              <div className="badge">{offer.target_country}</div>
              <h3>{offer.lender_name}</h3>
              <p>{offer.product_name}</p>
              <p className="muted">{offer.facility_type}</p>
              <p>${offer.min_amount_usd.toLocaleString()} to ${offer.max_amount_usd.toLocaleString()}</p>
              <p>{offer.tenor_days} day tenor • {offer.indicative_rate}</p>
              <p className="muted">{offer.collateral_requirement}</p>
              <p>{offer.notes}</p>
              <p>
                <a href={`mailto:${offer.contact_channel}`}>{offer.contact_channel}</a>
              </p>
              <div className="hero-actions" style={{ marginTop: 12 }}>
                <a className="inline-link" href={`/buyers?hs_code=${offer.eligible_hs_code}${country ? `&country=${country}` : ""}`}>
                  Review buyers
                </a>
                <a className="inline-link" href={`/watchlists?hs_code=${offer.eligible_hs_code}${country ? `&country=${country}` : ""}`}>
                  Save funding lane
                </a>
              </div>
            </div>
          ))
        )}
      </section>
    </main>
  );
}
