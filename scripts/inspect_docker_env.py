from urllib.parse import urlparse
from pydantic_settings import BaseSettings, SettingsConfigDict

class Env(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )
    database_url: str
    postgres_user: str
    postgres_db: str
    postgres_password: str

env = Env()
url = urlparse(env.database_url)

print("DATABASE HOST:", url.hostname)
print("DATABASE USER MATCH:", url.username == env.postgres_user)
print("DATABASE NAME MATCH:", url.path.lstrip("/") == env.postgres_db)
print("PASSWORD URL-SAFE:", all(
    c.isalnum() or c in "-._~" for c in env.postgres_password
))
