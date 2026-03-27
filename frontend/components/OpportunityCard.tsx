import Link from "next/link";

import { TradeOpportunity } from "@/lib/types";

export function OpportunityCard({ opportunity }: { opportunity: TradeOpportunity }) {
  const showUnavailablePrice = opportunity.source === "NBS" && opportunity.avg_price <= 0;

  return (
    <Link className="card" href={`/commodity/${opportunity.hs_code}`}>
      <div className="badge">{opportunity.target_country} · {opportunity.source}</div>
      <h3>{opportunity.product_name}</h3>
      <p className="muted">HS {opportunity.hs_code}</p>
      <div className="metric">{opportunity.demand_score.toFixed(1)}</div>
      <p className="muted">Demand score</p>
      <p>
        Avg. price{" "}
        {showUnavailablePrice
          ? "unavailable"
          : `${opportunity.source === "NBS" ? "" : "$"}${opportunity.avg_price.toLocaleString()} / ton`}
      </p>
      <p>Growth {opportunity.growth_rate.toFixed(1)}%</p>
      <p>Market size {opportunity.source === "NBS" ? "NGN " : "$"}{opportunity.market_size_usd.toLocaleString()}</p>
    </Link>
  );
}
