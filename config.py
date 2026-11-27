import os
from dotenv import load_dotenv

# Load .env for local development (no-op on Streamlit Cloud)
load_dotenv()


def _secret(key: str, default: str = "") -> str:
    """
    Priority order:
      1. st.secrets  — Streamlit Cloud (or local .streamlit/secrets.toml)
      2. os.getenv   — local .env / shell environment
      3. default     — hard-coded fallback
    """
    try:
        import streamlit as st
        val = st.secrets.get(key)
        if val is not None:
            return str(val)
    except Exception:
        pass
    return os.getenv(key, default)


class Settings:
    """
    Lazy-read settings so st.secrets is queried after Streamlit's
    runtime is fully initialised (important for Cloud deployments).
    """

    @property
    def gemini_api_key(self) -> str:
        return _secret("GEMINI_API_KEY", "")

    @property
    def gemini_model(self) -> str:
        return _secret("GEMINI_MODEL", "gemini-3.8-flash")

    @property
    def a2a_url(self) -> str:
        return _secret("A2A_URL", "http://127.0.0.1:8765")

    @property
    def api_url(self) -> str:
        return _secret("API_URL", "http://127.0.0.1:8000")

    @property
    def n8n_submission_webhook(self) -> str:
        return _secret(
            "N8N_SUBMISSION_WEBHOOK",
            "http://localhost:5678/webhook/proposal-submission",
        )

    @property
    def n8n_approval_webhook(self) -> str:
        return _secret(
            "N8N_APPROVAL_WEBHOOK",
            "http://localhost:5678/webhook/mentor-approved",
        )

    @property
    def database_path(self) -> str:
        # Default to /tmp on Streamlit Cloud (writable, ephemeral)
        # Set DATABASE_PATH in secrets to override
        return _secret("DATABASE_PATH", "/tmp/projecteval.db")


settings = Settings()
