# Message CRUD
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from models.models import Message
from crud.schemas.message import MessageCreate, MessageUpdate
from crud.operations.base_crud import BaseCRUD
from core.logger import get_logger

logger = get_logger("MessageCRUD")

class MessageCRUD(BaseCRUD[Message, MessageCreate, MessageUpdate]):
    """CRUD operations لـ Message"""
    
    def __init__(self):
        super().__init__(Message)
    
    async def get_by_conversation(self, session: AsyncSession, conversation_id: int) -> List[Message]:
        """الحصول على رسائل المحادثة"""
        try:
            result = await session.execute(
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.created_at)
            )
            return result.scalars().all()
        except Exception as e:
            logger.error(f"خطأ في الحصول على رسائل المحادثة {conversation_id}: {e}")
            raise

message_crud = MessageCRUD()
