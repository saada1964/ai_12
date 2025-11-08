from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

class LLMModelBase(BaseModel):
    """مخطط نموذج الذكاء الاصطناعي الأساسي"""
    name: str = Field(..., max_length=255, description="اسم النموذج")
    provider: str = Field(..., max_length=100, description="مقدم الخدمة")
    api_endpoint: Optional[str] = Field(None, description="رابط API")
    api_standard: str = Field(..., max_length=50, description="معيار API")
    api_key_name: Optional[str] = Field(None, max_length=100, description="اسم مفتاح API")
    price_per_million_input_tokens: Decimal = Field(..., description="سعر المليون رمز إدخال")
    price_per_million_output_tokens: Decimal = Field(..., description="سعر المليون رمز إخراج")
    role: Optional[str] = Field(None, max_length=50, description="دور النموذج")
    parameters: Optional[dict] = Field(None, description="المحددات")
    is_active: bool = Field(default=True, description="حالة النشاط")

class LLMModelCreate(LLMModelBase):
    """مخطط إنشاء نموذج AI جديد"""

class LLMModelUpdate(BaseModel):
    """مخطط تحديث نموذج AI"""
    name: Optional[str] = Field(None, max_length=255)
    provider: Optional[str] = Field(None, max_length=100)
    api_endpoint: Optional[str] = None
    api_standard: Optional[str] = Field(None, max_length=50)
    api_key_name: Optional[str] = Field(None, max_length=100)
    price_per_million_input_tokens: Optional[Decimal] = None
    price_per_million_output_tokens: Optional[Decimal] = None
    role: Optional[str] = Field(None, max_length=50)
    parameters: Optional[dict] = None
    is_active: Optional[bool] = None

class LLMModelRead(LLMModelBase):
    """مخطط قراءة بيانات نموذج AI"""
    id: int = Field(..., description="معرف النموذج")
    created_at: datetime = Field(..., description="تاريخ الإنشاء")
    updated_at: datetime = Field(..., description="تاريخ التحديث")
    
    model_config = ConfigDict(from_attributes=True)

class LLMModelListResponse(BaseModel):
    """استجابة قائمة نماذج AI"""
    items: List[LLMModelRead]
    total: int
    page: int
    size: int
    pages: int

class ModelPricing(BaseModel):
    """تسعير النموذج"""
    input_cost_per_1k: Decimal = Field(..., description="تكلفة الإدخال لكل 1000 رمز")
    output_cost_per_1k: Decimal = Field(..., description="تكلفة الإخراج لكل 1000 رمز")
    estimated_cost_for_1000_tokens: Decimal = Field(..., description="التكلفة المقدرة لـ 1000 رمز")
