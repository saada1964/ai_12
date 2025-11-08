from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

class UserBase(BaseModel):
    """مخطط المستخدم الأساسي"""
    username: str = Field(..., max_length=100, description="اسم المستخدم")
    email: EmailStr = Field(..., description="البريد الإلكتروني")
    balance: int = Field(default=100000, description="الرصيد (بالدقيقة)")
    is_active: bool = Field(default=True, description="حالة النشاط")
    memory_profile: dict = Field(default_factory=dict, description="ملف الذاكرة")

class UserCreate(UserBase):
    """مخطط إنشاء مستخدم جديد"""
    hashed_password: str = Field(..., min_length=8, description="كلمة المرور المشفرة")

class UserUpdate(BaseModel):
    """مخطط تحديث المستخدم"""
    username: Optional[str] = Field(None, max_length=100, description="اسم المستخدم")
    email: Optional[EmailStr] = None
    balance: Optional[int] = Field(None, description="الرصيد")
    is_active: Optional[bool] = None
    memory_profile: Optional[dict] = None

class UserRead(UserBase):
    """مخطط قراءة بيانات المستخدم"""
    id: int = Field(..., description="معرف المستخدم")
    created_at: datetime = Field(..., description="تاريخ الإنشاء")
    updated_at: datetime = Field(..., description="تاريخ التحديث")
    
    model_config = ConfigDict(from_attributes=True)

class UserProfile(BaseModel):
    """مخطط الملف الشخصي للمستخدم"""
    id: int
    username: str
    email: str
    balance: int
    total_conversations: int = 0
    total_files: int = 0
    total_messages: int = 0
    is_active: bool
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class UserStats(BaseModel):
    """إحصائيات المستخدم"""
    total_conversations: int
    total_messages: int
    total_files: int
    total_credit_used: int
    last_activity: Optional[datetime]
    
class UserListResponse(BaseModel):
    """استجابة قائمة المستخدمين"""
    items: List[UserRead]
    total: int
    page: int
    size: int
    pages: int
