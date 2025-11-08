#!/usr/bin/env python3
"""
ملف التشغيل السريع لنظام CRUD
FastAPI CRUD System Runner

Usage:
    python run.py                    # تشغيل في وضع التطوير
    python run.py --prod             # تشغيل في وضع الإنتاج
    python run.py --port 9000        # تشغيل على منفذ محدد
    python run.py --help             # عرض المساعدة
"""

import argparse
import sys
import os
from pathlib import Path

# إضافة المجلد الحالي إلى Python path
sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
from core.config import settings
from core.logger import logger
from database.database import init_db, close_db
from utils.helpers import ValidationHelper, SecurityHelper

async def check_dependencies():
    """فحص التبعيات والإعدادات"""
    logger.info("🔍 فحص التبعيات والإعدادات...")
    
    # فحص متغيرات البيئة الأساسية
    required_vars = [
        "DATABASE_URL",
        "SECRET_KEY"
    ]
    
    missing_vars = []
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        logger.error(f"❌ متغيرات البيئة المفقودة: {missing_vars}")
        logger.info("💡 يرجى إنشاء ملف .env بناءً على .env.example")
        return False
    
    # فحص الاتصال بقاعدة البيانات
    try:
        await init_db()
        logger.info("✅ تم الاتصال بقاعدة البيانات بنجاح")
    except Exception as e:
        logger.error(f"❌ فشل في الاتصال بقاعدة البيانات: {e}")
        return False
    
    return True

def print_banner():
    """طباعة شعار التطبيق"""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║    🚀 نظام CRUD شامل باستخدام FastAPI                      ║
║    📚 Complete CRUD System with FastAPI                     ║
║                                                              ║
║    ✨ المميزات:                                            ║
║    • 14 نموذج معقد مع علاقات متقدمة                        ║
║    • نظام CRUD شامل لكل نموذج                              ║
║    • API موثقة مع Swagger/OpenAPI                          ║
║    • Authentication & Authorization                         ║
║    • Rate Limiting & Error Handling                        ║
║    • اختبار شامل وموثقة مفصلة                             ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)

def print_system_info():
    """طباعة معلومات النظام"""
    print(f"""
🔧 معلومات النظام:
   • البيئة: {settings.environment}
   • وضع التطوير: {settings.debug}
   • إصدار API: {settings.api_version}
   • منفذ الخادم: 8000 (افتراضي)
   • قاعدة البيانات: PostgreSQL
   • التوثيق: /docs
   • ReDoc: /redoc
   • Health Check: /health
    """)

async def main():
    """الدالة الرئيسية"""
    parser = argparse.ArgumentParser(
        description="تشغيل نظام CRUD شامل",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
أمثلة:
  python run.py                    # تشغيل في وضع التطوير
  python run.py --prod             # تشغيل في وضع الإنتاج
  python run.py --port 9000        # تشغيل على منفذ محدد
  python run.py --check            # فحص الإعدادات فقط
        """
    )
    
    parser.add_argument(
        "--prod", 
        action="store_true", 
        help="تشغيل في وضع الإنتاج"
    )
    
    parser.add_argument(
        "--port", 
        type=int, 
        default=8000, 
        help="رقم المنفذ (افتراضي: 8000)"
    )
    
    parser.add_argument(
        "--host", 
        default="0.0.0.0", 
        help="عنوان الخادم (افتراضي: 0.0.0.0)"
    )
    
    parser.add_argument(
        "--check", 
        action="store_true", 
        help="فحص الإعدادات والتبعيات فقط"
    )
    
    parser.add_argument(
        "--info", 
        action="store_true", 
        help="عرض معلومات النظام"
    )
    
    args = parser.parse_args()
    
    # عرض الشعار
    print_banner()
    
    # عرض معلومات النظام
    if args.info or not args.check:
        print_system_info()
    
    # فحص التبعيات
    if not await check_dependencies():
        sys.exit(1)
    
    # إذا كان المطلوب فحص فقط
    if args.check:
        logger.info("✅ جميع الإعدادات والتبعيات صحيحة")
        return
    
    # تحديد وضع التشغيل
    if args.prod:
        os.environ["ENVIRONMENT"] = "production"
        os.environ["DEBUG"] = "false"
        logger.info("🟢 تم التبديل إلى وضع الإنتاج")
    else:
        os.environ["ENVIRONMENT"] = "development"
        os.environ["DEBUG"] = "true"
        logger.info("🟡 تم التبديل إلى وضع التطوير")
    
    # معلومات التشغيل
    logger.info(f"🌐 بدء تشغيل الخادم على: http://{args.host}:{args.port}")
    logger.info(f"📚 التوثيق التفاعلي: http://{args.host}:{args.port}/docs")
    logger.info(f"📖 ReDoc: http://{args.host}:{args.port}/redoc")
    logger.info(f"💚 Health Check: http://{args.host}:{args.port}/health")
    
    try:
        # تشغيل الخادم
        config = uvicorn.Config(
            "main:app",
            host=args.host,
            port=args.port,
            reload=not args.prod,
            log_level="info" if args.prod else "debug",
            access_log=True,
            workers=1 if args.prod else 1
        )
        
        server = uvicorn.Server(config)
        await server.serve()
        
    except KeyboardInterrupt:
        logger.info("🛑 تم إيقاف الخادم بواسطة المستخدم")
    except Exception as e:
        logger.error(f"❌ خطأ في تشغيل الخادم: {e}")
        sys.exit(1)
    finally:
        # إغلاق قاعدة البيانات
        try:
            await close_db()
            logger.info("🔄 تم إغلاق قاعدة البيانات")
        except:
            pass

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
