from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "NeuroVerse Dataset Platform"
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/neuroverse"
    redis_url: str = "redis://localhost:6379/0"
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "neuroverse-datasets"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
