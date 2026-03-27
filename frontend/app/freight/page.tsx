import Link from "next/link";

import { getFreightPlan } from "@/lib/api";

export default async function FreightPage({
  searchParams,
}: {
  searchParams: Promise<{ hs_code?: string; destination?: string }>;
}) {
  const params = await searchParams;
  const hsCode = params.hs_code?.trim() || "";
  const destination = params.destination?.trim().toUpperCase() || "";
  const plan = hsCode && destination ? await getFreightPlan(hsCode, destination).catch(() => null) : null;

  return (
    <main className="page-shell">
      <div className="eyebrow">Freight Desk</div>
      <h1>Estimate routes before you promise delivery</h1>
      <p className="muted">
        Use the route planner to compare seeded transit times, route notes, and indicative freight
        costs for a product and destination.
      </p>

      <form className="panel stacked-form" action="/freight" method="get" style={{ marginTop: 24 }}>
        <label>
          Product HS code
          <input name="hs_code" defaultValue={hsCode} placeholder="180100" />
        </label>
        <label>
          Destination country code
          <input name="destination" defaultValue={destination} placeholder="DE" />
        </label>
        <button type="submit">Plan route</button>
      </form>

      {!hsCode || !destination ? (
        <div className="panel" style={{ marginTop: 24 }}>
          <p>Try `180100` to `DE`, `080131` to `IN`, or `151590` to `CA`.</p>
        </div>
      ) : plan ? (
        <section style={{ marginTop: 24 }}>
          <div className="panel">
            <div className="badge">{plan.destination_country}</div>
            <h2>{plan.product_name}</h2>
            <p className="muted">{plan.advisory}</p>
            <div className="list" style={{ marginTop: 18 }}>
              {plan.routes.length === 0 ? (
                <div className="list-item">No seeded route guidance is available for this corridor yet.</div>
              ) : (
                plan.routes.map((route) => (
                  <div className="list-item" key={`${route.carrier_name}-${route.destination_port}`}>
                    <strong>{route.carrier_name}</strong> via {route.origin_port} to {route.destination_port}
                    <div>{route.transit_days} days • ${route.estimated_cost_usd.toLocaleString()} • {route.service_level}</div>
                    <div className="muted">{route.route_notes}</div>
                  </div>
                ))
              )}
            </div>
          </div>
        </section>
      ) : (
        <div className="panel" style={{ marginTop: 24 }}>
          <p>No freight plan was found for that route yet.</p>
        </div>
      )}

      <p style={{ marginTop: 18 }}>
        <Link href="/trade-finance">Need funding too? Open the trade finance desk.</Link>
      </p>
    </main>
  );
}
