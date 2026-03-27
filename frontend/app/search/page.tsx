import Link from "next/link";

import { searchProducts } from "@/lib/api";

export default async function SearchPage({
  searchParams,
}: {
  searchParams: Promise<{ q?: string }>;
}) {
  const params = await searchParams;
  const query = params.q?.trim() || "";
  const results = query ? await searchProducts(query) : [];

  return (
    <main className="page-shell">
      <div className="eyebrow">Product Search</div>
      <h1>Search results</h1>
      <p className="muted">Showing product matches for “{query || "nothing yet"}”.</p>

      <div className="grid" style={{ marginTop: 24 }}>
        {results.length === 0 ? (
          <div className="panel">
            <p>No products matched. Try a broader term like “cashew”, “hibiscus”, or “080131”.</p>
          </div>
        ) : (
          results.map((item) => (
            <Link className="card" key={item.hs_code} href={`/commodity/${item.hs_code}`}>
              <div className="badge">{item.category}</div>
              <h3>{item.hs_description}</h3>
              <p className="muted">HS {item.hs_code}</p>
            </Link>
          ))
        )}
      </div>
    </main>
  );
}
