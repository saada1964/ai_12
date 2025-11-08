from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

class PaymentMethodBase(BaseModel):
    """مخطط طريقة الدفع الأساسية"""
    name: str = Field(..., max_length=100, description="اسم طريقة الدفع")
    provider: str = Field(..., max_length=100, description="مقدم الخدمة")
    is_active: bool = Field(default=True, description="حالة النشاط")
    min_amount_usd: Decimal = Field(default=1.0, description="الحد الأدنى")
    max_amount_usd: Decimal = Field(default=1000.0, description="الحد الأقصى")
    supported_currencies: List[str] = Field(default=["USD"], description="العملات المدعومة")
    fees_percentage: Decimal = Field(default=0.0, description="نسبة الرسوم")
    fixed_fee_usd: Decimal = Field(default=0.0, description="رسوم ثابتة")
    meta_data: dict = Field(default_factory=dict, description="البيانات الإضافية")

class PaymentMethodCreate(PaymentMethodBase):
    """مخطط إنشاء طريقة دفع جديدة"""

class PaymentMethodUpdate(BaseModel):
    """مخطط تحديث طريقة الدفع"""
    name: Optional[str] = Field(None, max_length=100)
    provider: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None
    min_amount_usd: Optional[Decimal] = None
    max_amount_usd: Optional[Decimal] = None
    supported_currencies: Optional[List[str]] = None
    fees_percentage: Optional[Decimal] = None
    fixed_fee_usd: Optional[Decimal] = None
    meta_data: Optional[dict] = None

class PaymentMethodRead(PaymentMethodBase):
    """مخطط قراءة بيانات طريقة الدفع"""
    id: int = Field(..., description="معرف طريقة الدفع")
    created_at: datetime = Field(..., description="تاريخ الإنشاء")
    updated_at: datetime = Field(..., description="تاريخ التحديث")
    
    model_config = ConfigDict(from_attributes=True)

class PaymentMethodListResponse(BaseModel):
    """استجابة قائمة طرق الدفع"""
    items: List[PaymentMethodRead]
    total: int
    page: int
    size: int
    pages: int

class PaymentMethodDetails(PaymentMethodRead):
    """تفاصيل طريقة الدفع"""
    total_transactions: int
    total_volume: Decimal
    success_rate: float
    average_transaction_value: Decimal
