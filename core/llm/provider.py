from typing import Dict, Any, Optional, List, Union, AsyncGenerator
from core.logger import get_logger
from core.model_cache import get_model_by_role

logger = get_logger("LLMProvider")

DEFAULT_ROLES = {
    "planner": {
        "temperature": 0.7,  # نريد بعض الإبداع في التخطيط
        "max_tokens": 1000
    },
    "critic": {
        "temperature": 0.2,  # نريد نقداً متحفظاً
        "max_tokens": 800
    },
    "finalizer": {
        "temperature": 0.7,  # نريد بعض الإبداع في الصياغة النهائية
        "max_tokens": 1500
    },
    "default": {
        "temperature": 0.5,
        "max_tokens": 1000
    }
}

async def call_llm(
    prompt: str,
    role: str = "default",
    stream: bool = False,
    **kwargs
) -> Union[str, AsyncGenerator[str, None]]:
    """
    استدعاء نموذج LLM باستخدام الكاش.
    
    Args:
        prompt: النص المراد إرساله للنموذج
        role: دور النموذج (planner, critic, finalizer, default)
        stream: هل نريد نتيجة متدفقة
        **kwargs: معاملات إضافية للنموذج

    Returns:
        Union[str, AsyncGenerator[str, None]]: النص الناتج أو مولد للنص المتدفق
    """
    try:
        # 1. الحصول على النموذج من الكاش والمعاملات الافتراضية للدور
        model = get_model_by_role(role)
        if not model:
            logger.warning(f"لم يتم العثور على نموذج للدور {role}، استخدام النموذج الافتراضي")
            model = get_model_by_role("default")
            
        if not model:
            raise ValueError("لم يتم العثور على نموذج مناسب، تأكد من تهيئة الكاش بشكل صحيح")
            
        # 2. دمج المعاملات الافتراضية للدور مع المعاملات المخصصة
        role_params = DEFAULT_ROLES.get(role, DEFAULT_ROLES["default"]).copy()
        role_params.update(kwargs)  # المعاملات المخصصة تتجاوز الافتراضية

        if not model:
            raise ValueError("لم يتم العثور على نموذج مناسب")

        # 2. إعداد المعاملات
        params = model.get("parameters", {}).copy()
        params.update(kwargs)  # تحديث المعاملات بالقيم المخصصة

        # 3. تنفيذ الاستدعاء بناءً على النوع
        api_standard = model.get("api_standard")
        
        if api_standard == "openai":
            # TODO: تنفيذ استدعاء OpenAI
            pass
        elif api_standard == "anthropic":
            # TODO: تنفيذ استدعاء Anthropic
            pass
        else:
            raise ValueError(f"معيار API غير مدعوم: {api_standard}")

        # مؤقتاً، نعيد نصاً تجريبياً
        if stream:
            async def mock_stream():
                for word in "هذا نص تجريبي للاختبار".split():
                    yield word + " "
            return mock_stream()
        else:
            return "هذا نص تجريبي للاختبار"

    except Exception as e:
        logger.error(f"خطأ في استدعاء النموذج: {e}")
        raise