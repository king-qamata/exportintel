export type TradeOpportunity = {
  hs_code: string;
  product_name: string;
  target_country: string;
  demand_score: number;
  avg_price: number;
  market_size_usd: number;
  growth_rate: number;
  price_trend: string;
  source: string;
};

export type SearchResult = {
  hs_code: string;
  hs_description: string;
  category: string;
};

export type ComplianceResponse = {
  hs_code: string;
  product_name: string;
  destination_country: string;
  advisory: string;
  requirements: Array<{
    requirement_type: string;
    requirement_name: string;
    issuing_body: string;
    notes: string;
  }>;
};

export type BuyerProfile = {
  company_name: string;
  country: string;
  product_hs_code: string;
  product_name: string;
  verification_status: string;
  lead_score: number;
  verification_notes: string;
  contact_email: string;
  website: string;
  minimum_order_tons: number;
  last_verified_at: string;
};

export type FreightPlan = {
  hs_code: string;
  product_name: string;
  destination_country: string;
  advisory: string;
  routes: Array<{
    hs_code: string;
    destination_country: string;
    origin_port: string;
    destination_port: string;
    carrier_name: string;
    transit_days: number;
    estimated_cost_usd: number;
    service_level: string;
    route_notes: string;
  }>;
};

export type TradeFinanceOffer = {
  lender_name: string;
  product_name: string;
  eligible_hs_code: string;
  target_country: string;
  facility_type: string;
  min_amount_usd: number;
  max_amount_usd: number;
  indicative_rate: string;
  tenor_days: number;
  collateral_requirement: string;
  notes: string;
  contact_channel: string;
};

export type TradeRecord = {
  hs_code: string;
  product_name: string;
  importer_country: string;
  trade_value: number;
  trade_currency: string;
  quantity: number;
  quantity_unit: string;
  year: number;
  month: number;
  source: string;
};

export type SyncRun = {
  source: string;
  status: string;
  details: string;
  records_processed: number;
  started_at: string;
  finished_at: string | null;
};

export type UserAccount = {
  id: number;
  full_name: string;
  email: string;
  company_name: string | null;
  role: string | null;
  watchlist_count: number;
  created_at: string;
  last_active_at: string;
};

export type WatchlistItem = {
  id: number;
  watcher_email: string;
  hs_code: string;
  product_name: string;
  country: string;
  country_code: string | null;
  source_mode: string;
  note: string;
  created_at: string;
  alert_count: number;
};

export type WatchlistAlert = {
  watchlist_id: number;
  hs_code: string;
  product_name: string;
  country: string;
  country_code: string | null;
  source_mode: string;
  severity: string;
  title: string;
  message: string;
};

export type CommodityInsights = {
  hs_code: string;
  product_name: string;
  category: string;
  source_mode: string;
  price_history: Array<{ date: string; price: number; market: string }>;
  forecast: number[];
  top_importers: Array<{
    country: string;
    country_code: string;
    actionable: boolean;
    total_trade_value_usd: number;
    avg_price_usd: number;
  }>;
  freshness: Array<{
    source: string;
    trade_currency: string;
    latest_period: string;
    last_ingested_at: string | null;
  }>;
  market_analysis: Record<string, string | number>;
};

export type ImporterMarketSummary = {
  hs_code: string;
  product_name: string;
  country: string;
  country_code: string;
  source_mode: string;
  total_trade_value: number;
  trade_currency: string;
  avg_unit_price: number;
  recent_periods: string[];
  advisory: string;
};
