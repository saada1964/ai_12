from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime

class FileChunkBase(BaseModel):
    """مخطط جزء الملف الأساسي"""
    file_id: int = Field(..., description="معرف الملف")
    chunk_index: int = Field(..., description="فهرس الجزء")
    content: str = Field(..., description="محتوى الجزء")
    meta_data: dict = Field(default_factory=dict, description="البيانات الإضافية")

class FileChunkCreate(FileChunkBase):
    """مخطط إنشاء جزء ملف جديد"""

class FileChunkUpdate(BaseModel):
    """مخطط تحديث جزء الملف"""
    content: Optional[str] = None
    meta_data: Optional[dict] = None

class FileChunkRead(FileChunkBase):
    """مخطط قراءة بيانات جزء الملف"""
    id: int = Field(..., description="معرف الجزء")
    created_at: datetime = Field(..., description="تاريخ الإنشاء")
    
    model_config = ConfigDict(from_attributes=True)

class FileChunkListResponse(BaseModel):
    """استجابة قائمة أجزاء الملف"""
    items: List[FileChunkRead]
    total: int
    page: int
    size: int
    pages: int

class SemanticSearchResult(BaseModel):
    """نتيجة البحث الدلالي"""
    chunk: FileChunkRead
    similarity_score: float = Field(..., description="درجة التشابه")
    filename: str = Field(..., description="اسم الملف")
    chunk_index: int = Field(..., description="فهرس الجزء")
