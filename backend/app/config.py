from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "ExportIntel API"
    database_url: str = "postgresql+psycopg://exportintel:exportintel@localhost:5432/exportintel"
    cors_origins: str = "http://localhost:3000"
    bootstrap_seed: bool = False
    un_comtrade_base_url: str = "https://comtradeplus.un.org/ComtradeAPI/api/v1/get"
    un_comtrade_api_key: str | None = None
    un_comtrade_subscription_key: str | None = None
    nbs_user_agent: str = "ExportIntel/0.1 (+https://example.com)"
    sync_enabled: bool = False
    sync_interval_hours: int = 24
    sync_uncomtrade_reporter: str = "566"
    sync_uncomtrade_periods: str = ""
    sync_uncomtrade_commodities: str = ""
    sync_uncomtrade_frequency: str = "A"
    sync_uncomtrade_all_commodities: bool = False
    sync_uncomtrade_expand_annual_to_monthly: bool = False
    sync_nbs_sources: str = ""
    sync_nbs_quarters: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
