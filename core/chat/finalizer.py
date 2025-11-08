from typing import Dict, Any, Optional, AsyncGenerator
from core.chat.base import ChatComponent, ChatPlan, ExecutionResult
from core.logger import get_logger
from core.prompts import FINAL_ANSWER_PROMPT_TEMPLATE
from core.llm.provider import call_llm
from datetime import datetime

logger = get_logger("ChatFinalizer")

class ChatFinalizer(ChatComponent):
    """صائغ الإجابة النهائية - مسؤول عن تجميع وصياغة الإجابة النهائية"""

    async def process(
        self,
        plan: ChatPlan,
        query: str
    ) -> ExecutionResult:
        """
        صياغة الإجابة النهائية بناءً على نتائج تنفيذ الخطة.
        
        Args:
            plan: الخطة المنفذة مع نتائجها
            query: سؤال المستخدم الأصلي

        Returns:
            ExecutionResult: نتيجة الصياغة النهائية
        """
        try:
            # 1. تجميع نتائج الأدوات
            tool_results = {}
            for step_id, result in plan.results.items():
                if result.success:
                    tool_results[step_id] = result.output
                else:
                    tool_results[step_id] = f"ERROR: {result.error}"

            # 2. تجهيز موجه الصياغة النهائية
            prompt = FINAL_ANSWER_PROMPT_TEMPLATE.format(
                current_time=datetime.now().isoformat(),
                user_query=query,
                tool_outputs_context=tool_results
            )

            # 3. استدعاء النموذج
            if hasattr(self, 'stream') and self.stream:
                # استدعاء متدفق للنص العربي
                stream_generator = await call_llm(
                    prompt=prompt,
                    role="finalizer",
                    stream=True  # المعاملات الأخرى محددة في DEFAULT_ROLES
                )
                
                return ExecutionResult(
                    success=True,
                    output=stream_generator,
                    tokens_used=0  # سيتم حسابه لاحقاً
                )
            else:
                # استدعاء عادي
                final_answer = await call_llm(
                    prompt=prompt,
                    role="finalizer"  # المعاملات محددة في DEFAULT_ROLES
                )

            return ExecutionResult(
                success=True,
                output=final_answer,
                tokens_used=0,  # سيتم تحديثه من النموذج
                cost_usd=0.0    # سيتم تحديثه من النموذج
            )

        except Exception as e:
            logger.error(f"خطأ في صياغة الإجابة النهائية: {e}")
            return ExecutionResult(
                success=False,
                error="عذراً، حدث خطأ أثناء صياغة الإجابة النهائية"
            )