from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime

class ConversationBase(BaseModel):
    """مخطط المحادثة الأساسية"""
    user_id: int = Field(..., description="معرف المستخدم")
    title: str = Field(default="New Conversation", max_length=255, description="عنوان المحادثة")
    summary: Optional[str] = Field(None, description="ملخص المحادثة")
    total_messages: int = Field(default=0, description="عدد الرسائل")

class ConversationCreate(ConversationBase):
    """مخطط إنشاء محادثة جديدة"""

class ConversationUpdate(BaseModel):
    """مخطط تحديث المحادثة"""
    title: Optional[str] = Field(None, max_length=255)
    summary: Optional[str] = None
    total_messages: Optional[int] = None

class ConversationRead(ConversationBase):
    """مخطط قراءة بيانات المحادثة"""
    id: int = Field(..., description="معرف المحادثة")
    created_at: datetime = Field(..., description="تاريخ الإنشاء")
    updated_at: datetime = Field(..., description="تاريخ التحديث")
    
    model_config = ConfigDict(from_attributes=True)

class ConversationListResponse(BaseModel):
    """استجابة قائمة المحادثات"""
    items: List[ConversationRead]
    total: int
    page: int
    size: int
    pages: int

class ConversationDetails(ConversationRead):
    """تفاصيل المحادثة مع الرسالة الأخيرة"""
    last_message: Optional[str] = None
    message_count: int = 0
    tokens_used: int = 0
    cost_usd: float = 0.0
