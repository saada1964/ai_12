from typing import Dict, Any, Optional, List, AsyncGenerator, Tuple
from datetime import datetime
from core.chat.base import ChatPlan, ExecutionResult
from core.chat.planner import ChatPlanner
from core.chat.executor import ChatExecutor
from core.chat.critic import ChatCritic
from core.chat.finalizer import ChatFinalizer
from core.tool_cache import get_tool_by_name, get_active_tools
from core.logger import get_logger

logger = get_logger("ChatManager")

class ChatManager:
    """مدير المحادثة - المسؤول عن تنسيق عملية المحادثة الكاملة"""

    def __init__(
        self,
        model_name: str = "gpt-4",
        tools_cache: Optional[Dict[str, Any]] = None,
        stream: bool = True
    ):
        self.tools_cache = tools_cache or get_active_tools()
        self.stream = stream
        
        # إنشاء المكونات
        self.planner = ChatPlanner(model_name, self.tools_cache)
        self.executor = ChatExecutor(model_name)
        self.critic = ChatCritic(model_name)
        self.finalizer = ChatFinalizer(model_name)

    async def process_chat_stream(
        self,
        query: str,
        user_profile: Dict[str, Any],
        conversation_summary: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> AsyncGenerator[Tuple[str, Dict[str, Any]], None]:
        """
        معالجة طلب المحادثة مع دعم التدفق.

        Args:
            query: سؤال أو طلب المستخدم
            user_profile: ملف المستخدم الشخصي
            conversation_summary: ملخص المحادثة السابقة
            conversation_history: سجل المحادثة السابقة

        Yields:
            Tuple[str, Dict[str, Any]]: نوع الحدث والبيانات المرتبطة به
        """
        try:
            # 1. التخطيط
            yield "planning", {"status": "جاري تحليل الطلب وإنشاء خطة..."}
            plan = await self.planner.process(
                query=query,
                user_profile=user_profile,
                conversation_summary=conversation_summary,
                conversation_history=conversation_history
            )
            yield "plan_ready", {"plan": plan.to_dict()}

            # 2. النقد والتحسين
            yield "reviewing", {"status": "جاري مراجعة وتحسين الخطة..."}
            plan = await self.critic.process(plan, query)
            yield "plan_optimized", {"plan": plan.to_dict()}

            # 3. التنفيذ
            while not plan.is_complete():
                step = plan.next_step()
                if not step:
                    break

                step_id = step["step_id"]
                if "TOOL_CALL" in step:
                    # تنفيذ أداة
                    tool_call = step["TOOL_CALL"]
                    yield "executing_tool", {
                        "tool": tool_call["tool_name"],
                        "step_id": step_id
                    }
                    result = await self.executor._execute_tool(
                        tool_call["tool_name"],
                        tool_call.get("args", {})
                    )
                    plan.add_result(step_id, result)
                    yield "tool_result", {
                        "step_id": step_id,
                        "success": result.success,
                        "output": result.output if result.success else result.error
                    }

                elif "ANSWER" in step:
                    # معالجة إجابة
                    answer = step["ANSWER"]
                    content = await self.executor._process_answer(
                        answer["content"],
                        plan.results
                    )
                    if self.stream and "final_answer" in step_id:
                        # تدفق الإجابة النهائية كلمة بكلمة
                        for word in content.split():
                            yield "token", {"text": word + " "}
                    else:
                        yield "partial_answer", {"text": content}

            # 4. إرسال حدث الإكمال
            yield "complete", {
                "final_answer": plan.get_result("final_answer").output,
                "tokens_used": plan.total_tokens,
                "cost_usd": plan.total_cost,
                "tools_used": [
                    step["TOOL_CALL"]["tool_name"]
                    for step in plan.steps
                    if "TOOL_CALL" in step
                ],
                "updated_user_profile": plan.save_memory
            }

        except Exception as e:
            logger.error(f"خطأ في معالجة المحادثة: {e}")
            yield "error", {"error": str(e)}

    async def process_chat(
        self,
        query: str,
        user_profile: Dict[str, Any],
        conversation_summary: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        معالجة طلب المحادثة بالكامل.

        Args:
            query: سؤال أو طلب المستخدم
            user_profile: ملف المستخدم الشخصي
            conversation_summary: ملخص المحادثة السابقة
            conversation_history: سجل المحادثة السابقة

        Returns:
            Dict[str, Any]: نتيجة المحادثة متضمنة الإجابة والتكلفة والأدوات المستخدمة
        """
        try:
            # 1. التخطيط
            plan = await self.planner.process(
                query=query,
                user_profile=user_profile,
                conversation_summary=conversation_summary,
                conversation_history=conversation_history
            )

            # 2. النقد والتحسين
            plan = await self.critic.process(plan, query)

            # 3. التنفيذ
            plan = await self.executor.process(plan)

            # 4. الصياغة النهائية
            final_result = await self.finalizer.process(plan, query)

            # 5. تجميع النتائج
            tools_used = [
                step["TOOL_CALL"]["tool_name"]
                for step in plan.steps
                if "TOOL_CALL" in step
            ]

            return {
                "response": final_result.output,
                "updated_user_profile": plan.save_memory,
                "tokens_used": plan.total_tokens + final_result.tokens_used,
                "cost_usd": plan.total_cost + final_result.cost_usd,
                "tools_used": tools_used,
                "success": final_result.success,
                "error": final_result.error
            }

        except Exception as e:
            logger.error(f"خطأ في معالجة المحادثة: {e}")
            return {
                "response": "عذراً، حدث خطأ أثناء معالجة طلبك. الرجاء المحاولة مرة أخرى.",
                "updated_user_profile": None,
                "tokens_used": 0,
                "cost_usd": 0.0,
                "tools_used": [],
                "success": False,
                "error": str(e)
            }