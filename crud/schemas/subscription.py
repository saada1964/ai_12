from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

class SubscriptionBase(BaseModel):
    """مخطط الاشتراك الأساسي"""
    user_id: int = Field(..., description="معرف المستخدم")
    plan_name: str = Field(..., max_length=100, description="اسم الخطة")
    monthly_credits: int = Field(..., description="الرصيد الشهري")
    monthly_price_usd: Decimal = Field(..., description="السعر الشهري")
    payment_method_id: Optional[int] = Field(None, description="معرف طريقة الدفع")
    status: str = Field(default="active", max_length=50, description="حالة الاشتراك")
    starts_at: datetime = Field(..., description="تاريخ البداية")
    expires_at: datetime = Field(..., description="تاريخ انتهاء الصلاحية")
    next_billing_date: Optional[datetime] = Field(None, description="تاريخ الفوترة التالي")
    auto_renewal: bool = Field(default=True, description="التجديد التلقائي")
    meta_data: dict = Field(default_factory=dict, description="البيانات الإضافية")

class SubscriptionCreate(SubscriptionBase):
    """مخطط إنشاء اشتراك جديد"""

class SubscriptionUpdate(BaseModel):
    """مخطط تحديث الاشتراك"""
    plan_name: Optional[str] = Field(None, max_length=100)
    monthly_credits: Optional[int] = None
    monthly_price_usd: Optional[Decimal] = None
    payment_method_id: Optional[int] = None
    status: Optional[str] = Field(None, max_length=50)
    starts_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    next_billing_date: Optional[datetime] = None
    auto_renewal: Optional[bool] = None
    meta_data: Optional[dict] = None

class SubscriptionRead(SubscriptionBase):
    """مخطط قراءة بيانات الاشتراك"""
    id: int = Field(..., description="معرف الاشتراك")
    created_at: datetime = Field(..., description="تاريخ الإنشاء")
    updated_at: datetime = Field(..., description="تاريخ التحديث")
    
    model_config = ConfigDict(from_attributes=True)

class SubscriptionListResponse(BaseModel):
    """استجابة قائمة الاشتراكات"""
    items: List[SubscriptionRead]
    total: int
    page: int
    size: int
    pages: int

class SubscriptionDetails(SubscriptionRead):
    """تفاصيل الاشتراك"""
    remaining_credits: int
    credits_used_this_month: int
    days_until_expiry: int
    payment_method_name: Optional[str] = None

class SubscriptionPlan(BaseModel):
    """خطة الاشتراك"""
    name: str
    monthly_credits: int
    monthly_price_usd: Decimal
    features: List[str]
    is_popular: bool = False
