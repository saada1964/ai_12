import sys
from loguru import logger
from core.config import settings
import os

# إعداد مجلد السجلات
os.makedirs("logs", exist_ok=True)

# إزالة المعالجات الافتراضية
logger.remove()

# إضافة معالج للملف
logger.add(
    "logs/app_{time:YYYY-MM-DD}.log",
    rotation="00:00",  # تدوير يومياً
    retention="30 days",  # الاحتفاظ 30 يوم
    level=settings.log_level,
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
    encoding="utf-8"
)

# إضافة معالج ل stdout
logger.add(
    sys.stdout,
    level=settings.log_level if not settings.debug else "DEBUG",
    format="{time:HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
    colorize=True
)

# إضافة معالج للملف منفصل للأخطاء
logger.add(
    "logs/errors_{time:YYYY-MM-DD}.log",
    level="ERROR",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
    encoding="utf-8",
    rotation="00:00"
)

def get_logger(name: str = None):
    """الحصول على logger مع اسم محدد"""
    if name:
        return logger.bind(name=name)
    return logger

# تصدير logger للاستخدام العام
__all__ = ["logger", "get_logger"]
