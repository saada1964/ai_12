from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from models.models import Tool
from crud.schemas.tool import ToolCreate, ToolUpdate
from crud.operations.base_crud import BaseCRUD
from core.logger import get_logger

logger = get_logger("ToolCRUD")


async def _refresh_cache_safe() -> None:
    """Helper to refresh the tool cache while avoiding circular imports and
    centralizing error handling.
    """
    try:
        from core.tool_cache import refresh_tool_cache
        await refresh_tool_cache()
    except Exception:
        logger.exception("خطأ أثناء تحديث كاش الأدوات")


class ToolCRUD(BaseCRUD[Tool, ToolCreate, ToolUpdate]):
    """CRUD operations لـ Tool"""
    
    def __init__(self):
        super().__init__(Tool)
    
    async def get_by_name(self, session: AsyncSession, name: str) -> Optional[Tool]:
        """الحصول على أداة بالاسم"""
        try:
            result = await session.execute(select(Tool).where(Tool.name == name))
            tool = result.scalar_one_or_none()
            
            if tool:
                logger.info(f"تم العثور على الأداة بالاسم: {name}")
            else:
                logger.warning(f"لم يتم العثور على الأداة بالاسم: {name}")
            
            return tool
            
        except Exception as e:
            logger.error(f"خطأ في الحصول على الأداة {name}: {e}")
            raise
    
    async def get_active_tools(self, session: AsyncSession) -> List[Tool]:
        """الحصول على الأدوات النشطة"""
        try:
            result = await session.execute(
                select(Tool)
                .where(Tool.is_active == True)
                .order_by(Tool.name)
            )
            tools = result.scalars().all()
            
            logger.info(f"تم الحصول على {len(tools)} أداة نشطة")
            return tools
            
        except Exception as e:
            logger.error(f"خطأ في الحصول على الأدوات النشطة: {e}")
            raise

    # ----------------------- overrides to keep cache in sync -----------------------
    async def create(self, session: AsyncSession, obj_data: ToolCreate) -> Tool:
        created = await super().create(session=session, obj_data=obj_data)
        
        # refresh cache after successful create
        await _refresh_cache_safe()
        
        return created

    async def update(self, session: AsyncSession, id: int, obj_data: ToolUpdate) -> Optional[Tool]:
        updated = await super().update(session=session, id=id, obj_data=obj_data)
        if updated:
            await _refresh_cache_safe()
        return updated

    async def delete(self, session: AsyncSession, id: int) -> bool:
        success = await super().delete(session=session, id=id)
        if success:
            await _refresh_cache_safe()
        return success

    async def bulk_create(self, session: AsyncSession, obj_data_list: List[ToolCreate]) -> List[Tool]:
        created = await super().bulk_create(session=session, obj_data_list=obj_data_list)
        await _refresh_cache_safe()
        return created

    async def bulk_delete(self, session: AsyncSession, ids: List[int]) -> int:
        deleted_count = await super().bulk_delete(session=session, ids=ids)
        await _refresh_cache_safe()
        return deleted_count

    async def bulk_activate(self, session: AsyncSession, tool_ids: List[int]) -> int:
        """تفعيل عدة أدوات"""
        try:
            result = await session.execute(
                Tool.__table__.update()
                .where(Tool.id.in_(tool_ids))
                .values(is_active=True, updated_at=func.now())
            )
            await session.commit()
            
            activated_count = result.rowcount
            logger.info(f"تم تفعيل {activated_count} أداة")
            # Refresh cache after bulk activation
            await _refresh_cache_safe()
            return activated_count
            
        except Exception as e:
            logger.error(f"خطأ في تفعيل الأدوات: {e}")
            await session.rollback()
            raise

# تصدير instance
tool_crud = ToolCRUD()
