from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List

class ChatRequest(BaseModel):
    """طلب محادثة"""
    conversation_id: Optional[int] = Field(None, description="معرف المحادثة. إذا لم يتم تحديده سيتم إنشاء محادثة جديدة")
    query: str = Field(..., description="سؤال أو طلب المستخدم")
    user_id: int = Field(..., description="معرف المستخدم")
    user_profile: Optional[Dict[str, Any]] = Field(default={}, description="ملف المستخدم الشخصي")
    conversation_summary: Optional[str] = Field(None, description="ملخص المحادثة السابقة")
    conversation_history: Optional[List[Dict[str, Any]]] = Field(default=[], description="سجل المحادثة السابقة")

class ChatResponse(BaseModel):
    """استجابة المحادثة"""
    conversation_id: int = Field(..., description="معرف المحادثة")
    response: str = Field(..., description="رد النظام")
    updated_user_profile: Optional[Dict[str, Any]] = Field(None, description="ملف المستخدم المحدث")
    tokens_used: int = Field(default=0, description="عدد الرموز المستخدمة")
    cost_usd: float = Field(default=0.0, description="التكلفة بالدولار")
    tools_used: List[str] = Field(default=[], description="الأدوات المستخدمة في المحادثة")