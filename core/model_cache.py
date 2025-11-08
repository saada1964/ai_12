from typing import Dict, Any, Optional, List
from decimal import Decimal
from database.database import AsyncSessionLocal
from core.logger import get_logger
import os
import json

logger = get_logger("ModelCache")

# Caches
MODEL_CACHE_BY_NAME: Dict[str, Dict[str, Any]] = {}
MODEL_CACHE_BY_ID: Dict[int, Dict[str, Any]] = {}
MODEL_CACHE_BY_ROLE: Dict[str, Dict[str, Any]] = {}


def _model_to_dict(model) -> Dict[str, Any]:
    """Convert ORM model to plain dict and normalize types."""

    api_key = None
    if getattr(model, "api_key_name", None):
        api_key = os.getenv(model.api_key_name)
        if not api_key:
            logger.warning(f"API key not found in environment for model {model.name} (key name: {model.api_key_name})")

    def _dec(v):
        if isinstance(v, Decimal):
            return float(v)
        return v

    return {
        "id": model.id,
        "name": model.name,
        "provider": model.provider,
        "api_standard": model.api_standard,
        "api_endpoint": model.api_endpoint,
        "role": model.role,
        "description": getattr(model, "description", None),
        "price_per_million_input_tokens": _dec(getattr(model, "price_per_million_input_tokens", 0)),
        "price_per_million_output_tokens": _dec(getattr(model, "price_per_million_output_tokens", 0)),
        "api_key_name": getattr(model, "api_key_name", None),
        "api_key": api_key,
        "is_active": bool(getattr(model, "is_active", False)),
        "parameters": json.loads(getattr(model, "parameters", "{}")),
        "created_at": getattr(model, "created_at", None),
        "updated_at": getattr(model, "updated_at", None),
    }


async def load_model_cache() -> None:
    """Load active LLM models from the database into in-memory caches.

    This function is safe to call at startup and when you need to refresh the cache.
    """
    global MODEL_CACHE_BY_NAME, MODEL_CACHE_BY_ID, MODEL_CACHE_BY_ROLE
    logger.info("Loading model cache from database...")

    # import here to avoid circular import at module import time
    from crud.operations import llm_model_crud

    # use the project's async session maker directly
    async with AsyncSessionLocal() as session:
        models = await llm_model_crud.get_active_models(session)

        MODEL_CACHE_BY_NAME = {}
        MODEL_CACHE_BY_ID = {}
        MODEL_CACHE_BY_ROLE = {}

        for m in models:
            d = _model_to_dict(m)
            if d["is_active"]:
                MODEL_CACHE_BY_NAME[d["name"]] = d
                MODEL_CACHE_BY_ID[d["id"]] = d
                if d["role"] is not None:
                    MODEL_CACHE_BY_ROLE[d["role"]] = d

    logger.info(f"Model cache loaded: {len(MODEL_CACHE_BY_NAME)} models")


def get_model_by_name(name: str) -> Optional[Dict[str, Any]]:
    return MODEL_CACHE_BY_NAME.get(name)


def get_model_by_id(model_id: int) -> Optional[Dict[str, Any]]:
    return MODEL_CACHE_BY_ID.get(model_id)

def get_model_by_role(role: str) -> Optional[Dict[str, Any]]:
    return MODEL_CACHE_BY_ROLE.get(role)


def get_all_models() -> List[Dict[str, Any]]:
    return list(MODEL_CACHE_BY_ID.values())

def get_all_model_names() -> List[str]:
    return list(MODEL_CACHE_BY_NAME.keys())

def get_all_model_roles() -> List[int]:
    return list(MODEL_CACHE_BY_ROLE.keys())

async def refresh_model_cache() -> None:
    """Alias for reloading cache from DB."""
    await load_model_cache()
