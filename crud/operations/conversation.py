# Conversation CRUD
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from models.models import Conversation
from crud.schemas.conversation import ConversationCreate, ConversationUpdate
from crud.operations.base_crud import BaseCRUD
from core.logger import get_logger

logger = get_logger("ConversationCRUD")

class ConversationCRUD(BaseCRUD[Conversation, ConversationCreate, ConversationUpdate]):
    """CRUD operations لـ Conversation"""
    
    def __init__(self):
        super().__init__(Conversation)
    
    async def get_by_user(self, session: AsyncSession, user_id: int, skip: int = 0, limit: int = 100) -> List[Conversation]:
        """الحصول على محادثات المستخدم"""
        try:
            result = await session.execute(
                select(Conversation)
                .where(Conversation.user_id == user_id)
                .offset(skip)
                .limit(limit)
                .order_by(Conversation.updated_at.desc())
            )
            return result.scalars().all()
        except Exception as e:
            logger.error(f"خطأ في الحصول على محادثات المستخدم {user_id}: {e}")
            raise

conversation_crud = ConversationCRUD()
