import { BuyerProfile, CommodityInsights, ComplianceResponse, FreightPlan, ImporterMarketSummary, SearchResult, SyncRun, TradeFinanceOffer, TradeOpportunity, TradeRecord, UserAccount, WatchlistAlert, WatchlistItem } from "./types";

function getApiBaseUrl(): string {
  if (typeof window === "undefined") {
    return process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://backend:8000/api/v1";
  }

  return process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    const detail = payload && typeof payload.detail === "string" ? payload.detail : `API request failed for ${path}`;
    throw new Error(detail);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export function getOpportunities(limit = 6, source = "usd", year?: number, month?: number): Promise<TradeOpportunity[]> {
  const params = new URLSearchParams();
  params.set("exporter", "NG");
  params.set("limit", String(limit));
  params.set("source", source);
  if (year) {
    params.set("year", String(year));
  }
  if (month) {
    params.set("month", String(month));
  }
  return request<TradeOpportunity[]>(`/opportunities?${params.toString()}`);
}

export function searchProducts(query: string): Promise<SearchResult[]> {
  return request<SearchResult[]>(`/search?q=${encodeURIComponent(query)}`);
}

export function getCommodityInsights(hsCode: string, source = "usd"): Promise<CommodityInsights> {
  if (source === "usd") {
    return request<CommodityInsights>(`/commodity/${hsCode}/insights`);
  }
  return request<CommodityInsights>(`/commodity/${hsCode}/insights/source?source=${encodeURIComponent(source)}`);
}

export function getCompliance(hsCode: string, destination: string): Promise<ComplianceResponse> {
  return request<ComplianceResponse>(`/compliance?hs_code=${encodeURIComponent(hsCode)}&destination=${encodeURIComponent(destination)}`);
}

export function getBuyers(hsCode?: string, country?: string): Promise<BuyerProfile[]> {
  const params = new URLSearchParams();
  if (hsCode) {
    params.set("hs_code", hsCode);
  }
  if (country) {
    params.set("country", country);
  }
  return request<BuyerProfile[]>(`/buyers${params.toString() ? `?${params.toString()}` : ""}`);
}

export function getFreightPlan(hsCode: string, destination: string): Promise<FreightPlan> {
  return request<FreightPlan>(`/freight?hs_code=${encodeURIComponent(hsCode)}&destination=${encodeURIComponent(destination)}`);
}

export function getTradeFinance(hsCode?: string, country?: string): Promise<TradeFinanceOffer[]> {
  const params = new URLSearchParams();
  if (hsCode) {
    params.set("hs_code", hsCode);
  }
  if (country) {
    params.set("country", country);
  }
  return request<TradeFinanceOffer[]>(`/trade-finance${params.toString() ? `?${params.toString()}` : ""}`);
}

export function getTradeRecords(source?: string, hsCode?: string, limit = 50): Promise<TradeRecord[]> {
  const params = new URLSearchParams();
  if (source) {
    params.set("source", source);
  }
  if (hsCode) {
    params.set("hs_code", hsCode);
  }
  params.set("limit", String(limit));
  return request<TradeRecord[]>(`/trade-records?${params.toString()}`);
}

export function getImporterMarketSummary(hsCode: string, countryCode: string, source = "usd"): Promise<ImporterMarketSummary> {
  return request<ImporterMarketSummary>(
    `/commodity/${encodeURIComponent(hsCode)}/market/${encodeURIComponent(countryCode)}?source=${encodeURIComponent(source)}`
  );
}

export function getSyncRuns(limit = 6): Promise<SyncRun[]> {
  return request<SyncRun[]>(`/sync-runs?limit=${limit}`);
}

export function getAccount(email: string): Promise<UserAccount> {
  return request<UserAccount>(`/account?email=${encodeURIComponent(email)}`);
}

export function createAccount(payload: {
  full_name: string;
  email: string;
  company_name?: string;
  role?: string;
}): Promise<UserAccount> {
  return request<UserAccount>("/account", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getWatchlists(email: string): Promise<WatchlistItem[]> {
  return request<WatchlistItem[]>(`/watchlists?email=${encodeURIComponent(email)}`);
}

export function createWatchlist(payload: {
  watcher_email: string;
  hs_code: string;
  country_code?: string;
  source_mode?: string;
  note?: string;
}): Promise<WatchlistItem> {
  return request<WatchlistItem>("/watchlists", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function deleteWatchlist(id: number, email: string): Promise<{ deleted: boolean }> {
  return request<{ deleted: boolean }>(`/watchlists/${id}?email=${encodeURIComponent(email)}`, {
    method: "DELETE",
  });
}

export function getWatchlistAlerts(email: string): Promise<WatchlistAlert[]> {
  return request<WatchlistAlert[]>(`/alerts?email=${encodeURIComponent(email)}`);
}
