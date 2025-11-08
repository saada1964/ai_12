from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

class CreditTransactionBase(BaseModel):
    """مخطط معاملة الشحن الأساسية"""
    user_id: int = Field(..., description="معرف المستخدم")
    credit_code_id: Optional[int] = Field(None, description="معرف كود الشحن")
    transaction_type: str = Field(..., max_length=50, description="نوع المعاملة")
    amount: int = Field(..., description="المبلغ")
    amount_usd: Decimal = Field(default=0.0, description="المبلغ بالدولار")
    payment_method: Optional[str] = Field(None, max_length=50, description="طريقة الدفع")
    payment_id: Optional[str] = Field(None, max_length=255, description="معرف الدفع")
    status: str = Field(default="pending", max_length=50, description="حالة المعاملة")
    meta_data: dict = Field(default_factory=dict, description="البيانات الإضافية")
    processed_by: Optional[int] = Field(None, description="معالج المعاملة --- IGNORE ---")

class CreditTransactionCreate(CreditTransactionBase):
    """مخطط إنشاء معاملة شحن جديدة"""

class CreditTransactionUpdate(BaseModel):
    """مخطط تحديث معاملة الشحن"""
    status: Optional[str] = Field(None, max_length=50)
    amount_usd: Optional[Decimal] = None
    payment_id: Optional[str] = Field(None, max_length=255)
    meta_data: Optional[dict] = None

class CreditTransactionRead(CreditTransactionBase):
    """مخطط قراءة بيانات معاملة الشحن"""
    id: int = Field(..., description="معرف المعاملة")
    created_at: datetime = Field(..., description="تاريخ الإنشاء")
    updated_at: datetime = Field(..., description="تاريخ التحديث")
    
    model_config = ConfigDict(from_attributes=True)

class CreditTransactionListResponse(BaseModel):
    """استجابة قائمة معاملات الشحن"""
    items: List[CreditTransactionRead]
    total: int
    page: int
    size: int
    pages: int

class TransactionSummary(BaseModel):
    """ملخص المعاملة"""
    total_credit_purchased: int
    total_credit_used: int
    total_amount_spent: Decimal
    successful_transactions: int
    failed_transactions: int
    period_start: datetime
    period_end: datetime
