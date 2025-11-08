from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

class PaymentRecordBase(BaseModel):
    """مخطط سجل الدفع الأساسي"""
    credit_transaction_id: int = Field(..., description="معرف معاملة الشحن")
    payment_method_id: int = Field(..., description="معرف طريقة الدفع")
    external_payment_id: Optional[str] = Field(None, max_length=255, description="معرف الدفع الخارجي")
    payment_intent_id: Optional[str] = Field(None, max_length=255, description="معرف نية الدفع")
    session_id: Optional[str] = Field(None, max_length=255, description="معرف الجلسة")
    amount_usd: Decimal = Field(..., description="المبلغ بالدولار")
    currency: str = Field(default="USD", max_length=10, description="العملة")
    status: str = Field(default="pending", max_length=50, description="حالة الدفع")
    gateway_response: dict = Field(default_factory=dict, description="استجابة البوابة")
    webhook_data: dict = Field(default_factory=dict, description="بيانات الويب هوك --- IGNORE ---")
    completed_at: Optional[datetime] = Field(None, description="تاريخ الإكمال")

class PaymentRecordCreate(PaymentRecordBase):
    """مخطط إنشاء سجل دفع جديد"""

class PaymentRecordUpdate(BaseModel):
    """مخطط تحديث سجل الدفع"""
    status: Optional[str] = Field(None, max_length=50)
    gateway_response: Optional[dict] = None
    webhook_data: Optional[dict] = None
    completed_at: Optional[datetime] = None

class PaymentRecordRead(PaymentRecordBase):
    """مخطط قراءة بيانات سجل الدفع"""
    id: int = Field(..., description="معرف سجل الدفع")
    created_at: datetime = Field(..., description="تاريخ الإنشاء")
    updated_at: datetime = Field(..., description="تاريخ التحديث")
    
    model_config = ConfigDict(from_attributes=True)

class PaymentRecordListResponse(BaseModel):
    """استجابة قائمة سجلات الدفع"""
    items: List[PaymentRecordRead]
    total: int
    page: int
    size: int
    pages: int

class PaymentAnalytics(BaseModel):
    """تحليلات الدفع"""
    total_successful_payments: int
    total_failed_payments: int
    total_volume: Decimal
    average_payment_size: Decimal
    success_rate: float
    method_breakdown: dict
    currency_breakdown: dict
    period_start: datetime
    period_end: datetime
