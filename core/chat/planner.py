import json
from typing import Dict, Any, List, Optional
from core.chat.base import ChatComponent, ChatPlan, ExecutionResult
from core.logger import get_logger
from core.prompts import PLANNER_PROMPT_TEMPLATE
from core.llm.provider import call_llm
from datetime import datetime

logger = get_logger("ChatPlanner")

class ChatPlanner(ChatComponent):
    """مخطط المحادثة - مسؤول عن تحليل طلب المستخدم وإنشاء خطة التنفيذ"""

    def __init__(
        self,
        model_name: str = "gpt-4",
        tools_cache: Optional[Dict[str, Any]] = None
    ):
        super().__init__(model_name)
        self.tools_cache = tools_cache or {}

    def _get_tools_description(self) -> str:
        """إنشاء وصف منسق للأدوات المتاحة"""
        return "\n".join([
            f"- {tool['name']}: {tool['description']}"
            for tool in self.tools_cache.values()
        ])

    async def process(
        self,
        query: str,
        user_profile: Dict[str, Any],
        conversation_summary: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> ChatPlan:
        """
        تحليل طلب المستخدم وإنشاء خطة تنفيذ.
        
        Args:
            query: سؤال أو طلب المستخدم
            user_profile: ملف المستخدم الشخصي
            conversation_summary: ملخص المحادثة السابقة
            conversation_history: سجل المحادثة السابقة

        Returns:
            ChatPlan: خطة التنفيذ
        """
        try:
            # 1. تجهيز الموجه
            prompt = PLANNER_PROMPT_TEMPLATE.format(
                current_time=datetime.now().isoformat(),
                tools_description=self._get_tools_description(),
                user_profile=user_profile,
                conversation_summary=conversation_summary or "",
                conversation_history=conversation_history or [],
                user_query=query
            )

            # 2. استدعاء النموذج
            response_text = await call_llm(
                prompt=prompt,
                role="planner"  # المعاملات مثل temperature وmax_tokens محددة في DEFAULT_ROLES
            )
            
            # 3. تحليل الاستجابة
            try:
                # البحث عن كتلة JSON في النص
                json_start = response_text.find("{")
                json_end = response_text.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = response_text[json_start:json_end]
                    response = json.loads(json_str)
                else:
                    raise ValueError("لم يتم العثور على JSON في استجابة النموذج")
            except json.JSONDecodeError as e:
                logger.error(f"خطأ في تحليل JSON من استجابة النموذج: {e}")
                raise ValueError(f"استجابة النموذج غير صالحة: {e}")
            except ValueError as e:
                logger.error(f"خطأ في معالجة استجابة النموذج: {e}")
                raise

            # 3. تحليل الاستجابة وإنشاء الخطة
            plan = ChatPlan(
                intent=response.get("intent", "direct_answer"),
                steps=response.get("plan", []),
                save_memory=response.get("SAVE_MEMORY")
            )

            return plan

        except Exception as e:
            logger.error(f"خطأ في إنشاء خطة المحادثة: {e}")
            # في حالة الفشل، نعيد خطة بسيطة للرد على الخطأ
            return ChatPlan(
                intent="direct_answer",
                steps=[{
                    "step_id": "error_response",
                    "description": "الرد على خطأ في التخطيط",
                    "ANSWER": {
                        "content": "عذراً، حدث خطأ أثناء معالجة طلبك. الرجاء المحاولة مرة أخرى."
                    }
                }]
            )