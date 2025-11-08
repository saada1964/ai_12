from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

class UsageLogBase(BaseModel):
    """مخطط سجل الاستخدام الأساسي"""
    user_id: int = Field(..., description="معرف المستخدم")
    conversation_id: int = Field(..., description="معرف المحادثة")
    action_type: str = Field(..., max_length=50, description="نوع الإجراء")
    model_name: Optional[str] = Field(None, max_length=255, description="اسم النموذج")
    tool_name: Optional[str] = Field(None, max_length=255, description="اسم الأداة")
    input_tokens: int = Field(default=0, description="عدد رموز الإدخال")
    output_tokens: int = Field(default=0, description="عدد رموز الإخراج")
    cost_usd: Decimal = Field(default=0.0, description="التكلفة بالدولار")
    duration_ms: Optional[int] = Field(None, description="المدة بالملي ثانية")

class UsageLogCreate(UsageLogBase):
    """مخطط إنشاء سجل استخدام جديد"""

class UsageLogUpdate(BaseModel):
    """مخطط تحديث سجل الاستخدام"""
    action_type: Optional[str] = Field(None, max_length=50)
    model_name: Optional[str] = Field(None, max_length=255)
    tool_name: Optional[str] = Field(None, max_length=255)
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    cost_usd: Optional[Decimal] = None
    duration_ms: Optional[int] = None

class UsageLogRead(UsageLogBase):
    """مخطط قراءة بيانات سجل الاستخدام"""
    id: int = Field(..., description="معرف السجل")
    created_at: datetime = Field(..., description="تاريخ الإنشاء")
    
    model_config = ConfigDict(from_attributes=True)

class UsageLogListResponse(BaseModel):
    """استجابة قائمة سجلات الاستخدام"""
    items: List[UsageLogRead]
    total: int
    page: int
    size: int
    pages: int

class UsageStats(BaseModel):
    """إحصائيات الاستخدام"""
    total_requests: int
    total_input_tokens: int
    total_output_tokens: int
    total_cost: Decimal
    average_duration: Optional[float]
    period_start: datetime
    period_end: datetime
