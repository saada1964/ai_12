# FileChunk CRUD
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models.models import FileChunk
from crud.schemas.file_chunk import FileChunkCreate, FileChunkUpdate
from crud.operations.base_crud import BaseCRUD
from core.logger import get_logger

logger = get_logger("FileChunkCRUD")

class FileChunkCRUD(BaseCRUD[FileChunk, FileChunkCreate, FileChunkUpdate]):
    """CRUD operations لـ FileChunk"""
    
    def __init__(self):
        super().__init__(FileChunk)
    
    async def get_by_file(self, session: AsyncSession, file_id: int) -> List[FileChunk]:
        """الحصول على أجزاء الملف"""
        try:
            result = await session.execute(
                select(FileChunk).where(FileChunk.file_id == file_id).order_by(FileChunk.chunk_index)
            )
            return result.scalars().all()
        except Exception as e:
            logger.error(f"خطأ في الحصول على أجزاء الملف {file_id}: {e}")
            raise

file_chunk_crud = FileChunkCRUD()
