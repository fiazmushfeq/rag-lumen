from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://rag_user:rag_pass@localhost:5432/rag_kb"

    # API Keys
    anthropic_api_key: str = ""
    voyage_api_key: str = ""

    # Embedding
    embed_model: str = "voyage-3"
    embed_dim: int = 1024

    # Chunking
    chunk_size: int = 512
    chunk_overlap: int = 50

    # Retrieval
    top_k: int = 5

    # Generation
    claude_model: str = "claude-sonnet-4-6"
    max_tokens: int = 1024

    model_config = {"env_file": ".env", "case_sensitive": False}


settings = Settings()
