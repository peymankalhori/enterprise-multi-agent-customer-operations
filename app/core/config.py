from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Enterprise Multi-Agent Customer Operations"
    app_env: str = "development"
    debug: bool = True
    operator_api_token: SecretStr = SecretStr("")
    operator_id: str = "local-operator"

    cloudflare_account_id: str = ""
    cloudflare_api_token: SecretStr = SecretStr("")
    cloudflare_model: str = "@cf/zai-org/glm-4.7-flash"
    cloudflare_embedding_model: str = "@cf/baai/bge-m3"

    database_url: str = (
        "postgresql+asyncpg://multiagent:change_me@localhost:5432/multiagent"
    )

    langgraph_recursion_limit: int = 25
    max_replan_attempts: int = 3
    max_tool_retries: int = 2

    @property
    def cloudflare_base_url(self) -> str:
        return (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{self.cloudflare_account_id}/ai/v1"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()