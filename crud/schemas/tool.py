from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

class ToolBase(BaseModel):
    """مخطط الأداة الأساسي"""
    name: str = Field(..., max_length=255, description="اسم الأداة")
    description: str = Field(..., description="وصف الأداة")
    function_name: str = Field(..., max_length=255, description="اسم الدالة")
    price_usd: Decimal = Field(default=0.0, description="السعر بالدولار الأمريكي")
    api_key_name: Optional[str] = Field(None, max_length=100, description="اسم مفتاح API")
    is_active: bool = Field(default=True, description="حالة النشاط")
    parameters: dict = Field(default_factory=dict, description="المحددات")

class ToolCreate(ToolBase):
    """مخطط إنشاء أداة جديدة"""

class ToolUpdate(BaseModel):
    """مخطط تحديث الأداة"""
    name: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    function_name: Optional[str] = Field(None, max_length=255)
    price_usd: Optional[Decimal] = None
    api_key_name: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None
    parameters: Optional[dict] = None

class ToolRead(ToolBase):
    """مخطط قراءة بيانات الأداة"""
    id: int = Field(..., description="معرف الأداة")
    created_at: datetime = Field(..., description="تاريخ الإنشاء")
    updated_at: datetime = Field(..., description="تاريخ التحديث")
    
    model_config = ConfigDict(from_attributes=True)

class ToolListResponse(BaseModel):
    """استجابة قائمة الأدوات"""
    items: List[ToolRead]
    total: int
    page: int
    size: int
    pages: int

class ToolFunction(BaseModel):
    """دالة الأداة"""
    name: str
    description: str
    parameters: dict
    return_type: Optional[str] = None
    example_usage: Optional[str] = None
