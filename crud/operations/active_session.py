# ActiveSession CRUD
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from models.models import ActiveSession
from crud.schemas.active_session import ActiveSessionCreate, ActiveSessionUpdate
from crud.operations.base_crud import BaseCRUD
from core.logger import get_logger

logger = get_logger("ActiveSessionCRUD")

class ActiveSessionCRUD(BaseCRUD[ActiveSession, ActiveSessionCreate, ActiveSessionUpdate]):
    """CRUD operations لـ ActiveSession"""
    
    def __init__(self):
        super().__init__(ActiveSession)
    
    async def get_by_user(self, session: AsyncSession, user_id: int) -> List[ActiveSession]:
        """الحصول على جلسات المستخدم النشطة"""
        try:
            result = await session.execute(
                select(ActiveSession)
                .where(and_(ActiveSession.user_id == user_id, ActiveSession.is_active == True))
                .order_by(ActiveSession.last_activity.desc())
            )
            return result.scalars().all()
        except Exception as e:
            logger.error(f"خطأ في الحصول على جلسات المستخدم {user_id}: {e}")
            raise
    
    async def get_by_token(self, session: AsyncSession, token: str) -> Optional[ActiveSession]:
        """الحصول على الجلسة برمز الجلسة"""
        try:
            result = await session.execute(
                select(ActiveSession).where(ActiveSession.session_token == token)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"خطأ في الحصول على الجلسة برمز {token}: {e}")
            raise

active_session_crud = ActiveSessionCRUD()
