import Link from "next/link";

import { getTradeRecords } from "@/lib/api";

export default async function NbsPage({
  searchParams,
}: {
  searchParams: Promise<{ hs_code?: string }>;
}) {
  const params = await searchParams;
  const hsCode = params.hs_code?.trim() || "";
  const records = await getTradeRecords("NBS", hsCode || undefined, 100).catch(() => []);

  return (
    <main className="page-shell">
      <div className="eyebrow">NBS Bulletin</div>
      <h1>Browse ingested NBS trade records</h1>
      <p className="muted">
        This view shows raw NBS-backed records directly, without converting naira values into the
        USD analytics layer.
      </p>

      <form className="panel stacked-form" action="/nbs" method="get" style={{ marginTop: 24 }}>
        <label>
          Optional product HS code
          <input name="hs_code" defaultValue={hsCode} placeholder="080131" />
        </label>
        <button type="submit">Filter records</button>
      </form>

      <section className="grid" style={{ marginTop: 24 }}>
        {records.length === 0 ? (
          <div className="panel">
            <p>No NBS records matched. Try clearing the filter or ingesting another quarter.</p>
          </div>
        ) : (
          records.map((record, index) => (
            <div className="card" key={`${record.hs_code}-${record.importer_country}-${record.year}-${record.month}-${index}`}>
              <div className="badge">{record.source}</div>
              <h3>{record.product_name}</h3>
              <p className="muted">HS {record.hs_code}</p>
              <p>{record.importer_country}</p>
              <p>{record.trade_currency} {record.trade_value.toLocaleString()}</p>
              <p>{record.quantity.toLocaleString()} {record.quantity_unit}</p>
              <p>Period: {record.year}-{String(record.month).padStart(2, "0")}</p>
            </div>
          ))
        )}
      </section>

      <p style={{ marginTop: 18 }}>
        <Link href="/?source=nbs">Use the NBS source toggle on the home page.</Link>
      </p>
    </main>
  );
}
