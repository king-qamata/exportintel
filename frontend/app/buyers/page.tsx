import { getBuyers } from "@/lib/api";

export default async function BuyersPage({
  searchParams,
}: {
  searchParams: Promise<{ hs_code?: string; country?: string }>;
}) {
  const params = await searchParams;
  const hsCode = params.hs_code?.trim() || "";
  const country = params.country?.trim().toUpperCase() || "";
  const buyers = await getBuyers(hsCode || undefined, country || undefined).catch(() => []);

  return (
    <main className="page-shell">
      <div className="eyebrow">Buyer Verification</div>
      <h1>Filter buyer leads before you chase them</h1>
      <p className="muted">
        This MVP view tracks internal verification notes for example buyers. Use it to triage leads,
        not as a replacement for payment protection or legal review.
      </p>
      <div className="hero-actions" style={{ marginTop: 16 }}>
        <a className="inline-link" href="/watchlists">
          Open watchlists
        </a>
        <a className="inline-link" href="/nbs">
          Browse NBS trade records
        </a>
        {hsCode ? (
          <a className="inline-link" href={`/watchlists?hs_code=${hsCode}${country ? `&country=${country}` : ""}`}>
            Save this lane
          </a>
        ) : null}
      </div>

      <form className="panel stacked-form" action="/buyers" method="get" style={{ marginTop: 24 }}>
        <label>
          Product HS code
          <input name="hs_code" defaultValue={hsCode} placeholder="080131" />
        </label>
        <label>
          Buyer country code
          <input name="country" defaultValue={country} placeholder="VN" />
        </label>
        <button type="submit">Find buyers</button>
      </form>

      <section className="grid" style={{ marginTop: 24 }}>
        {buyers.length === 0 ? (
          <div className="panel">
            <p>No buyer profiles matched yet. Try `080131` and `VN`, or clear the filters.</p>
            <p className="muted">
              To add more leads, import a buyer CSV with
              {" "}
              <code>python -m app.import_buyers --source /app/data/buyers.example.csv</code>.
            </p>
            <p className="muted">
              Start with corridor-specific files, for example Ghana marine buyers for `8905900000`,
              instead of trying to build a global buyer directory all at once.
            </p>
          </div>
        ) : (
          buyers.map((buyer) => (
            <div className="card" key={`${buyer.company_name}-${buyer.country}`}>
              <div className={`badge ${buyer.verification_status !== "verified" ? "badge-warn" : ""}`}>
                {buyer.verification_status} · score {buyer.lead_score}
              </div>
              <h3>{buyer.company_name}</h3>
              <p className="muted">{buyer.country}</p>
              <p>{buyer.product_name}</p>
              <p>Min order: {buyer.minimum_order_tons} tons</p>
              <p>Last checked: {buyer.last_verified_at}</p>
              <p className="muted">{buyer.verification_notes}</p>
              <p>
                <a href={`mailto:${buyer.contact_email}`}>{buyer.contact_email}</a>
              </p>
              <p>
                <a href={buyer.website} target="_blank" rel="noreferrer">
                  {buyer.website}
                </a>
              </p>
              <div className="hero-actions" style={{ marginTop: 12 }}>
                <a className="inline-link" href={`/watchlists?hs_code=${buyer.product_hs_code}${country ? `&country=${country}` : ""}`}>
                  Watch this market
                </a>
                <a className="inline-link" href={`/trade-finance?hs_code=${buyer.product_hs_code}${country ? `&country=${country}` : ""}`}>
                  Check finance
                </a>
              </div>
            </div>
          ))
        )}
      </section>
    </main>
  );
}
