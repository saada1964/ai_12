from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

class MessageBase(BaseModel):
    """مخطط الرسالة الأساسية"""
    conversation_id: int = Field(..., description="معرف المحادثة")
    user_id: int = Field(..., description="معرف المستخدم")
    role: str = Field(..., max_length=20, description="دور الرسالة (user/assistant)")
    content: str = Field(..., description="محتوى الرسالة")
    tokens_used: int = Field(default=0, description="عدد الرموز المستخدمة")
    cost_usd: Decimal = Field(default=0.0, description="التكلفة بالدولار")

class MessageCreate(MessageBase):
    """مخطط إنشاء رسالة جديدة"""

class MessageUpdate(BaseModel):
    """مخطط تحديث الرسالة"""
    content: Optional[str] = None
    tokens_used: Optional[int] = None
    cost_usd: Optional[Decimal] = None

class MessageRead(MessageBase):
    """مخطط قراءة بيانات الرسالة"""
    id: int = Field(..., description="معرف الرسالة")
    created_at: datetime = Field(..., description="تاريخ الإنشاء")
    
    model_config = ConfigDict(from_attributes=True)

class MessageListResponse(BaseModel):
    """استجابة قائمة الرسائل"""
    items: List[MessageRead]
    total: int
    page: int
    size: int
    pages: int

class MessageWithContext(MessageRead):
    """الرسالة مع السياق"""
    conversation_title: Optional[str] = None
    user_username: Optional[str] = None
    model_name: Optional[str] = None
