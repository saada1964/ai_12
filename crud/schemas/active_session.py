from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime

class ActiveSessionBase(BaseModel):
    """مخطط الجلسة النشطة الأساسية"""
    user_id: int = Field(..., description="معرف المستخدم")
    session_token: str = Field(..., max_length=255, description="رمز الجلسة")
    refresh_token: str = Field(..., max_length=255, description="رمز التحديث")
    device_info: dict = Field(default_factory=dict, description="معلومات الجهاز")
    ip_address: Optional[str] = Field(None, max_length=45, description="عنوان IP")
    user_agent: Optional[str] = Field(None, description="معلومات المتصفح")
    is_active: bool = Field(default=True, description="حالة النشاط")
    expires_at: datetime = Field(..., description="تاريخ انتهاء الصلاحية")

class ActiveSessionCreate(ActiveSessionBase):
    """مخطط إنشاء جلسة نشطة جديدة"""

class ActiveSessionUpdate(BaseModel):
    """مخطط تحديث الجلسة النشطة"""
    device_info: Optional[dict] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    is_active: Optional[bool] = None
    last_activity: Optional[datetime] = None
    expires_at: Optional[datetime] = None

class ActiveSessionRead(ActiveSessionBase):
    """مخطط قراءة بيانات الجلسة النشطة"""
    id: int = Field(..., description="معرف الجلسة")
    last_activity: datetime = Field(..., description="آخر نشاط")
    created_at: datetime = Field(..., description="تاريخ الإنشاء")
    
    model_config = ConfigDict(from_attributes=True)

class ActiveSessionListResponse(BaseModel):
    """استجابة قائمة الجلسات النشطة"""
    items: List[ActiveSessionRead]
    total: int
    page: int
    size: int
    pages: int

class SessionToken(BaseModel):
    """مخطط رمز الجلسة"""
    access_token: str = Field(..., description="رمز الوصول")
    refresh_token: str = Field(..., description="رمز التحديث")
    token_type: str = Field(default="bearer", description="نوع الرمز")
    expires_in: int = Field(..., description="انتهاء الصلاحية (ثانية)")
