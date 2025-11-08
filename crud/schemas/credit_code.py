from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

class CreditCodeBase(BaseModel):
    """مخطط كود الشحن الأساسي"""
    code: str = Field(..., max_length=50, description="كود الشحن")
    name: str = Field(..., max_length=255, description="اسم الكود")
    description: Optional[str] = Field(None, description="وصف الكود")
    credit_amount: int = Field(..., description="كمية الشحن")
    discount_percentage: Decimal = Field(default=0.0, description="نسبة الخصم")
    max_uses: int = Field(default=1, description="الحد الأقصى للاستخدام")
    current_uses: int = Field(default=0, description="الاستخدام الحالي")
    is_active: bool = Field(default=True, description="حالة النشاط")
    expires_at: Optional[datetime] = Field(None, description="تاريخ انتهاء الصلاحية")
    created_by: Optional[int] = Field(None, description="منشئ الكود")

class CreditCodeCreate(CreditCodeBase):
    """مخطط إنشاء كود شحن جديد"""

class CreditCodeUpdate(BaseModel):
    """مخطط تحديث كود الشحن"""
    name: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    credit_amount: Optional[int] = None
    discount_percentage: Optional[Decimal] = None
    max_uses: Optional[int] = None
    current_uses: Optional[int] = None
    is_active: Optional[bool] = None
    expires_at: Optional[datetime] = None

class CreditCodeRead(CreditCodeBase):
    """مخطط قراءة بيانات كود الشحن"""
    id: int = Field(..., description="معرف الكود")
    created_at: datetime = Field(..., description="تاريخ الإنشاء")
    updated_at: datetime = Field(..., description="تاريخ التحديث")
    
    model_config = ConfigDict(from_attributes=True)

class CreditCodeListResponse(BaseModel):
    """استجابة قائمة أكواد الشحن"""
    items: List[CreditCodeRead]
    total: int
    page: int
    size: int
    pages: int

class CreditCodeValidation(BaseModel):
    """التحقق من صحة كود الشحن"""
    is_valid: bool = Field(..., description="صحيح أم لا")
    code: str
    credit_amount: int = 0
    discount_percentage: Decimal = 0.0
    remaining_uses: int = 0
    expires_at: Optional[datetime] = None
    error_message: Optional[str] = None
