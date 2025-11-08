from typing import Dict, Any, Optional, List
from abc import ABC, abstractmethod

class ChatComponent(ABC):
    """الفئة الأساسية لجميع مكونات المحادثة"""
    
    def __init__(self, model_name: str = "gpt-4"):
        self.model_name = model_name
    
    @abstractmethod
    async def process(self, *args, **kwargs):
        """تنفيذ العملية الأساسية للمكون"""
        pass


class ExecutionResult:
    """نتيجة تنفيذ خطوة في المحادثة"""
    
    def __init__(
        self,
        success: bool,
        output: Optional[Any] = None,
        error: Optional[str] = None,
        tokens_used: int = 0,
        cost_usd: float = 0.0
    ):
        self.success = success
        self.output = output
        self.error = error
        self.tokens_used = tokens_used
        self.cost_usd = cost_usd

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "output": self.output,
            "error": self.error,
            "tokens_used": self.tokens_used,
            "cost_usd": self.cost_usd
        }


class ChatPlan:
    """خطة المحادثة التي يتم إنشاؤها بواسطة المخطط"""
    
    def __init__(
        self,
        intent: str,
        steps: List[Dict[str, Any]],
        save_memory: Optional[Dict[str, Any]] = None
    ):
        self.intent = intent
        self.steps = steps
        self.save_memory = save_memory
        self.current_step = 0
        self.results: Dict[str, ExecutionResult] = {}

    def next_step(self) -> Optional[Dict[str, Any]]:
        """الحصول على الخطوة التالية في الخطة"""
        if self.current_step < len(self.steps):
            step = self.steps[self.current_step]
            self.current_step += 1
            return step
        return None

    def add_result(self, step_id: str, result: ExecutionResult):
        """إضافة نتيجة تنفيذ خطوة"""
        self.results[step_id] = result

    def get_result(self, step_id: str) -> Optional[ExecutionResult]:
        """الحصول على نتيجة تنفيذ خطوة"""
        return self.results.get(step_id)

    def is_complete(self) -> bool:
        """التحقق مما إذا تم تنفيذ جميع الخطوات"""
        return self.current_step >= len(self.steps)

    @property
    def total_tokens(self) -> int:
        """إجمالي الرموز المستخدمة"""
        return sum(r.tokens_used for r in self.results.values())

    @property
    def total_cost(self) -> float:
        """إجمالي التكلفة"""
        return sum(r.cost_usd for r in self.results.values())

    def to_dict(self) -> Dict[str, Any]:
        """تحويل الخطة إلى قاموس"""
        return {
            "intent": self.intent,
            "steps": self.steps,
            "save_memory": self.save_memory,
            "current_step": self.current_step,
            "results": {
                k: v.to_dict() for k, v in self.results.items()
            }
        }