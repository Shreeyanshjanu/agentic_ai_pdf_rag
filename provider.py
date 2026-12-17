"""The only model integration point. No provider settings in the UI or graph."""

import os
from functools import lru_cache

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

load_dotenv()


class ConfigurationError(ValueError):
    pass


@lru_cache(maxsize=1)
def get_model() -> BaseChatModel:
    endpoint = os.getenv("LLM_BASE_URL", "").strip().rstrip("/")
    model = os.getenv("LLM_MODEL", "").strip()
    if endpoint:
        key = os.getenv("LLM_API_KEY", "").strip()
        if not key or not model:
            raise ConfigurationError(
                "Set LLM_API_KEY and LLM_MODEL for the custom endpoint."
            )
    else:
        # Never send the xAI key to a custom URL.
        endpoint = "https://api.x.ai/v1"
        key = os.getenv("XAI_API_KEY", "").strip()
        model = model or "grok-4.7"
        if not key:
            raise ConfigurationError(
                "Chat needs a model key. Set XAI_API_KEY in .env or in the Space's secrets, "
                "then restart the app. You can still preview your PDF."
            )
    api = os.getenv(
        "LLM_API", "responses" if endpoint == "https://api.x.ai/v1" else "chat"
    )
    if api not in ("responses", "chat"):
        raise ConfigurationError("LLM_API must be responses or chat.")
    return init_chat_model(
        model=model,
        model_provider="openai",
        api_key=key,
        base_url=endpoint,
        use_responses_api=api == "responses",
        timeout=60,
        max_retries=1,
        **({"store": False} if api == "responses" else {}),
    )
