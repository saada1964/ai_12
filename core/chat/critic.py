import json
from typing import Dict, Any, Optional, List
from core.chat.base import ChatComponent, ChatPlan
from core.logger import get_logger
from core.prompts import CRITIC_PROMPT_TEMPLATE
from core.llm.provider import call_llm

logger = get_logger("ChatCritic")

class ChatCritic(ChatComponent):
    """ناقد المحادثة - مسؤول عن تحليل وتحسين خطة المحادثة"""

    def _needs_review(self, plan: ChatPlan) -> bool:
        """
        تحديد ما إذا كانت الخطة تحتاج إلى مراجعة.
        نراجع الخطة فقط إذا:
        1. كانت تحتوي على أكثر من خطوة
        2. تستخدم أدوات
        """
        if len(plan.steps) <= 1:
            return False
            
        has_tools = any(
            "TOOL_CALL" in step
            for step in plan.steps
        )
        
        return has_tools

    async def process(
        self,
        plan: ChatPlan,
        query: str
    ) -> ChatPlan:
        """
        تحليل وتحسين خطة المحادثة.
        
        Args:
            plan: الخطة الأصلية
            query: سؤال المستخدم الأصلي

        Returns:
            ChatPlan: الخطة المحسنة أو الخطة الأصلية إذا لم تكن هناك حاجة للتحسين
        """
        try:
            # 1. التحقق مما إذا كانت الخطة تحتاج لمراجعة
            if not self._needs_review(plan):
                logger.info("الخطة لا تحتاج لمراجعة (بسيطة أو بدون أدوات)")
                return plan

            # 2. تجهيز موجه الناقد
            prompt = CRITIC_PROMPT_TEMPLATE.format(
                user_query=query,
                original_plan=plan.to_dict()
            )

            # 3. استدعاء النموذج
            response_text = await call_llm(
                prompt=prompt,
                role="critic"  # المعاملات محددة في DEFAULT_ROLES
            )
            
            # تحليل الاستجابة
            try:
                json_start = response_text.find("{")
                json_end = response_text.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = response_text[json_start:json_end]
                    response = json.loads(json_str)
                else:
                    raise ValueError("لم يتم العثور على JSON في استجابة الناقد")
            except json.JSONDecodeError as e:
                logger.error(f"خطأ في تحليل JSON من استجابة الناقد: {e}")
                return plan  # نعيد الخطة الأصلية في حالة الخطأ
            except ValueError as e:
                logger.error(f"خطأ في معالجة استجابة الناقد: {e}")
                return plan

            # 3. تحليل الاستجابة
            if response.get("critique_passed", False):
                # الخطة جيدة، لا حاجة للتحسين
                return plan

            # 4. إنشاء خطة محسنة
            improved_plan = response.get("improved_plan", {})
            if improved_plan:
                return ChatPlan(
                    intent=improved_plan.get("intent", plan.intent),
                    steps=improved_plan.get("plan", plan.steps),
                    save_memory=improved_plan.get("SAVE_MEMORY", plan.save_memory)
                )

            # إذا لم يتم العثور على تحسينات، نعيد الخطة الأصلية
            return plan

        except Exception as e:
            logger.error(f"خطأ في تحليل الخطة: {e}")
            # في حالة الفشل، نعيد الخطة الأصلية
            return plan