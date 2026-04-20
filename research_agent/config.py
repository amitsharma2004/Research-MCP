"""Configuration loaded from environment variables."""
import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY: str | None = os.getenv("GROQ_API_KEY")
TAVILY_API_KEY: str | None = os.getenv("TAVILY_API_KEY")
SQLITE_DB_PATH: str = os.getenv("SQLITE_DB_PATH", "./feedback.db")
MAX_AGENT_ITERATIONS: int = int(os.getenv("MAX_AGENT_ITERATIONS", "8"))
GROQ_MODEL: str = "openai/gpt-oss-20b"
GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
PINECONE_API_KEY: str | None = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX: str = os.getenv("PINECONE_INDEX", "research-agent")


def validate_startup() -> None:
    """Raise a clear error if required env vars are missing."""
    missing = []
    if not GROQ_API_KEY:
        missing.append("GROQ_API_KEY")
    if not TAVILY_API_KEY:
        missing.append("TAVILY_API_KEY")
    if missing:
        raise RuntimeError(
            f"Missing required environment variables: {', '.join(missing)}. "
            "Set them in your .env file or shell before starting the server."
        )
