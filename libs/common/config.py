from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="HCP_", extra="ignore")

    env: str = "local"  # local | dev | stg | prod
    llm_provider: str = "ollama"  # ollama | azure_openai
    llm_model: str = "gemma4:e2b"
    embed_provider: str = "ollama"
    embed_model: str = "nomic-embed-text"
    ollama_url: str = "http://localhost:11434"

    # Azure Blob Storage
    blob_connection_string: str | None = None
    opensearch_url: str = "http://localhost:9200"
    index_name: str = "clinical-chunks"


settings = Settings()
