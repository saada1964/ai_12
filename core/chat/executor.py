from typing import Dict, Any, List, Optional
from core.chat.base import ChatComponent, ChatPlan, ExecutionResult
from core.logger import get_logger
from core.tool_cache import get_tool_by_name

logger = get_logger("ChatExecutor")

class ChatExecutor(ChatComponent):
    """منفذ المحادثة - مسؤول عن تنفيذ خطة المحادثة"""

    async def _execute_tool(self, tool_name: str, args: Dict[str, Any]) -> ExecutionResult:
        """تنفيذ أداة محددة"""
        try:
            tool = get_tool_by_name(tool_name)
            if not tool:
                return ExecutionResult(
                    success=False,
                    error=f"الأداة '{tool_name}' غير موجودة"
                )

            # TODO: تنفيذ استدعاء الأداة هنا
            # يجب التعامل مع:
            # 1. التحقق من صلاحية المعاملات
            # 2. التحقق من توفر مفتاح API إذا كان مطلوباً
            # 3. تتبع استخدام الرموز والتكلفة

            return ExecutionResult(
                success=True,
                output="نتيجة تجريبية"  # سيتم استبدالها بالنتيجة الحقيقية
            )

        except Exception as e:
            logger.error(f"خطأ في تنفيذ الأداة {tool_name}: {e}")
            return ExecutionResult(
                success=False,
                error=str(e)
            )

    async def _process_answer(self, content: str, results: Dict[str, ExecutionResult]) -> str:
        """معالجة محتوى الإجابة واستبدال المتغيرات"""
        processed = content
        for step_id, result in results.items():
            if result.success:
                placeholder = f"$${step_id}.output$$"
                processed = processed.replace(placeholder, str(result.output))
        return processed

    async def process(self, plan: ChatPlan) -> ChatPlan:
        """
        تنفيذ خطة المحادثة خطوة بخطوة.
        
        Args:
            plan: خطة المحادثة المراد تنفيذها

        Returns:
            ChatPlan: الخطة نفسها بعد إضافة نتائج التنفيذ
        """
        while not plan.is_complete():
            step = plan.next_step()
            if not step:
                break

            step_id = step["step_id"]
            
            if "TOOL_CALL" in step:
                # تنفيذ أداة
                tool_call = step["TOOL_CALL"]
                result = await self._execute_tool(
                    tool_call["tool_name"],
                    tool_call.get("args", {})
                )
                plan.add_result(step_id, result)
                
            elif "ANSWER" in step:
                # معالجة إجابة
                answer = step["ANSWER"]
                content = await self._process_answer(
                    answer["content"],
                    plan.results
                )
                plan.add_result(
                    step_id,
                    ExecutionResult(success=True, output=content)
                )

        return plan