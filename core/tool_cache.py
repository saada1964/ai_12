from typing import Dict, Any, Optional, List
import os

from crud.operations import tool_crud
from database.database import AsyncSessionLocal
from core.logger import get_logger

logger = get_logger("ToolCache")

# Caches
TOOL_CACHE_BY_NAME: Dict[str, Dict[str, Any]] = {}
TOOL_CACHE_BY_ID: Dict[int, Dict[str, Any]] = {}


def _tool_to_dict(tool) -> Dict[str, Any]:
    """Convert ORM tool to plain dict and normalize types."""
    # Get API key from environment if api_key_name is set
    api_key = None
    if getattr(tool, "api_key_name", None):
        api_key = os.getenv(tool.api_key_name)
        if not api_key:
            logger.warning(f"API key not found in environment for tool {tool.name} (key name: {tool.api_key_name})")

    return {
        "id": tool.id,
        "name": tool.name,
        "description": tool.description,
        "function_name": tool.function_name,
        "parameters": tool.parameters,
        "api_key_name": getattr(tool, "api_key_name", None),
        "api_key": api_key,
        "price_usd": float(getattr(tool, "price_usd", 0)),
        "is_active": bool(getattr(tool, "is_active", False)),
        "created_at": getattr(tool, "created_at", None),
        "updated_at": getattr(tool, "updated_at", None),
    }


async def load_tool_cache() -> None:
    """Load active tools from the database into in-memory caches.
    
    This function is safe to call at startup and when you need to refresh the cache.
    """
    global TOOL_CACHE_BY_NAME, TOOL_CACHE_BY_ID
    logger.info("تحميل كاش الأدوات من قاعدة البيانات...")

    # Import here to avoid circular imports
    async with AsyncSessionLocal() as session:
        tools = await tool_crud.get_active_tools(session)

        TOOL_CACHE_BY_NAME = {}
        TOOL_CACHE_BY_ID = {}

        for t in tools:
            d = _tool_to_dict(t)
            if d["is_active"]:
                TOOL_CACHE_BY_NAME[d["name"]] = d
                TOOL_CACHE_BY_ID[d["id"]] = d

    logger.info(f"تم تحميل كاش الأدوات: {len(TOOL_CACHE_BY_NAME)} أداة")


def get_tool_by_name(name: str) -> Optional[Dict[str, Any]]:
    return TOOL_CACHE_BY_NAME.get(name)


def get_tool_by_id(tool_id: int) -> Optional[Dict[str, Any]]:
    return TOOL_CACHE_BY_ID.get(tool_id)


def get_all_tools() -> List[Dict[str, Any]]:
    return list(TOOL_CACHE_BY_ID.values())


def get_all_tool_names() -> List[str]:
    return list(TOOL_CACHE_BY_NAME.keys())


async def refresh_tool_cache() -> None:
    """Alias for reloading cache from DB."""
    await load_tool_cache()