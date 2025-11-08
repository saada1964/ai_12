from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime

class FileBase(BaseModel):
    """مخطط الملف الأساسي"""
    user_id: int = Field(..., description="معرف المستخدم")
    filename: str = Field(..., max_length=255, description="اسم الملف")
    original_filename: str = Field(..., max_length=255, description="الاسم الأصلي")
    file_path: str = Field(..., description="مسار الملف")
    file_size: Optional[int] = Field(None, description="حجم الملف")
    mime_type: Optional[str] = Field(None, max_length=100, description="نوع MIME")
    file_type: Optional[str] = Field(None, max_length=50, description="نوع الملف")
    processing_status: str = Field(default="pending", max_length=50, description="حالة المعالجة")
    vector_count: int = Field(default=0, description="عدد المتجهات")

class FileCreate(FileBase):
    """مخطط إنشاء ملف جديد"""

class FileUpdate(BaseModel):
    """مخطط تحديث الملف"""
    filename: Optional[str] = Field(None, max_length=255)
    original_filename: Optional[str] = Field(None, max_length=255)
    file_size: Optional[int] = None
    mime_type: Optional[str] = Field(None, max_length=100)
    file_type: Optional[str] = Field(None, max_length=50)
    processing_status: Optional[str] = Field(None, max_length=50)
    vector_count: Optional[int] = None

class FileRead(FileBase):
    """مخطط قراءة بيانات الملف"""
    id: int = Field(..., description="معرف الملف")
    created_at: datetime = Field(..., description="تاريخ الإنشاء")
    updated_at: datetime = Field(..., description="تاريخ التحديث")
    
    model_config = ConfigDict(from_attributes=True)

class FileListResponse(BaseModel):
    """استجابة قائمة الملفات"""
    items: List[FileRead]
    total: int
    page: int
    size: int
    pages: int

class FileDetails(FileRead):
    """تفاصيل الملف مع المعلومات الإضافية"""
    chunk_count: int = 0
    processing_progress: float = 0.0
    last_processed_at: Optional[datetime] = None

class FileUploadResponse(BaseModel):
    """استجابة رفع الملف"""
    file: FileRead
    upload_url: str
    processing_started: bool
