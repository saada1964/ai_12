# File CRUD
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models.models import File
from crud.schemas.file import FileCreate, FileUpdate
from crud.operations.base_crud import BaseCRUD
from core.logger import get_logger

logger = get_logger("FileCRUD")

class FileCRUD(BaseCRUD[File, FileCreate, FileUpdate]):
    """CRUD operations لـ File"""
    
    def __init__(self):
        super().__init__(File)
    
    async def get_by_user(self, session: AsyncSession, user_id: int) -> List[File]:
        """الحصول على ملفات المستخدم"""
        try:
            result = await session.execute(
                select(File).where(File.user_id == user_id).order_by(File.created_at.desc())
            )
            return result.scalars().all()
        except Exception as e:
            logger.error(f"خطأ في الحصول على ملفات المستخدم {user_id}: {e}")
            raise

file_crud = FileCRUD()
