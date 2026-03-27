import Link from "next/link";

import { getCompliance } from "@/lib/api";

export default async function CompliancePage({
  searchParams,
}: {
  searchParams: Promise<{ hs_code?: string; destination?: string }>;
}) {
  const params = await searchParams;
  const hsCode = params.hs_code?.trim() || "";
  const destination = params.destination?.trim().toUpperCase() || "";
  const result = hsCode && destination ? await getCompliance(hsCode, destination).catch(() => null) : null;

  return (
    <main className="page-shell">
      <div className="eyebrow">Compliance Center</div>
      <h1>Check export paperwork before you quote</h1>
      <p className="muted">
        Start with a product HS code and destination country. This MVP view is advisory and should
        be confirmed before shipment.
      </p>
      <div className="hero-actions" style={{ marginTop: 16 }}>
        <Link className="inline-link" href="/buyers">
          Review buyers
        </Link>
        <Link className="inline-link" href="/freight">
          Compare freight
        </Link>
        <Link className="inline-link" href="/watchlists">
          Open watchlists
        </Link>
      </div>

      <form className="panel stacked-form" action="/compliance" method="get" style={{ marginTop: 24 }}>
        <label>
          Product HS code
          <input name="hs_code" defaultValue={hsCode} placeholder="180100" />
        </label>
        <label>
          Destination country code
          <input name="destination" defaultValue={destination} placeholder="DE" />
        </label>
        <button type="submit">Check requirements</button>
      </form>

      {!hsCode || !destination ? (
        <div className="panel" style={{ marginTop: 24 }}>
          <p>Try `180100` to `DE`, `080131` to `IN`, or `151590` to `CA`.</p>
        </div>
      ) : result ? (
        <section style={{ marginTop: 24 }}>
          <div className="panel">
            <div className="badge">{result.destination_country}</div>
            <h2>{result.product_name}</h2>
            <p className="muted">{result.advisory}</p>
            <div className="list" style={{ marginTop: 18 }}>
              {result.requirements.length === 0 ? (
                <div className="list-item">No seed guidance available yet for this route.</div>
              ) : (
                result.requirements.map((item) => (
                  <div className="list-item" key={`${item.requirement_type}-${item.requirement_name}`}>
                    <strong>{item.requirement_type}</strong>: {item.requirement_name}
                    <div className="muted">{item.issuing_body}</div>
                    <div>{item.notes}</div>
                  </div>
                ))
              )}
            </div>
            <div className="hero-actions" style={{ marginTop: 18 }}>
              <Link className="inline-link" href={`/buyers?hs_code=${result.hs_code}&country=${destination}`}>
                Check buyers for this route
              </Link>
              <Link className="inline-link" href={`/freight?hs_code=${result.hs_code}&destination=${destination}`}>
                Compare freight options
              </Link>
              <Link className="inline-link" href={`/watchlists?hs_code=${result.hs_code}&country=${destination}`}>
                Save route to watchlist
              </Link>
            </div>
          </div>
        </section>
      ) : (
        <div className="panel" style={{ marginTop: 24 }}>
          <p>No compliance guidance was found for that combination yet.</p>
        </div>
      )}

      <p style={{ marginTop: 18 }}>
        <Link href="/buyers">Need buyers too? Open the buyer verification desk.</Link>
      </p>
    </main>
  );
}
