import os

from dotenv import load_dotenv

load_dotenv()

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "bedrock").strip().lower()  # bedrock | ollama
AWS_REGION = os.getenv("AWS_REGION", "us-west-2")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
MAIN_MODEL_ID = os.getenv("MAIN_MODEL_ID", "").strip()
FAST_MODEL_ID = os.getenv("FAST_MODEL_ID", "").strip() or MAIN_MODEL_ID
DB_PATH = os.getenv("DB_PATH", "assistant.db")
MAX_TOOL_ROUNDS = int(os.getenv("MAX_TOOL_ROUNDS", "5"))


def require_models() -> None:
    if not MAIN_MODEL_ID:
        raise SystemExit(
            "MAIN_MODEL_ID is not set. For Bedrock run `python scripts/list_models.py`; "
            "for Ollama use a pulled model name such as qwen3:8b. Put it in .env"
        )
