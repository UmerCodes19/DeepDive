from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Dict, Literal

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Provider & Model selection
    llm_provider: Literal["gemini", "openai", "ollama"] = "gemini"
    gemini_model: str = "gemini-2.5-flash"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"

    # API Keys & Gating
    gemini_api_key: str = ""
    openai_api_key: str = ""
    tavily_api_key: str = ""
    serper_api_key: str = ""
    demo_mode: bool = False

    # Research & Scraping Limits
    max_searches_per_query: int = 15
    depth_search_budgets: Dict[str, int] = {"quick": 3, "standard": 8, "deep": 15}
    request_timeout_seconds: int = 20
    max_fetch_bytes: int = 500_000  # 500 KB limit
    top_n_sources_to_read: int = 3  # read at most 3 sources per sub-question pool

settings = Settings()


