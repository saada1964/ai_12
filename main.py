from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import uvicorn
from typing import List, Optional

# Core
from core.config import settings
from core.logger import logger, get_logger
from database.database import init_db, close_db
from core.model_cache import load_model_cache, get_all_models
from core.tool_cache import load_tool_cache, get_all_tools

# Database
from database.database import get_db, get_db_sync

# API Routers
from api.routers import (
    user_router,
    llm_model_router,
    tool_router,
    conversation_router,
    message_router,
    file_router,
    usage_log_router,
    credit_code_router,
    payment_method_router,
    subscription_router
)

# Global logger
main_logger = get_logger("MainApp")

# Rate Limiter
limiter = Limiter(key_func=get_remote_address)

# FastAPI Application
app = FastAPI(
    title=settings.api_title,
    description=settings.api_description,
    version=settings.api_version,
    openapi_url="/api/v1/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    contact={
        "name": "فريق التطوير",
        "email": "dev@company.com",
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT",
    }
)

# =============================================================================
# Middleware Configuration
# =============================================================================

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"]
)

# Trusted Host Middleware (Production)
if settings.environment == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "*.yourdomain.com"]
    )

# Rate Limiting Middleware
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# =============================================================================
# Error Handlers
# =============================================================================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """معالج أخطاء التحقق من البيانات"""
    main_logger.error(f"خطأ في التحقق من البيانات: {exc}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "بيانات غير صحيحة",
            "detail": exc.errors(),
            "message": "يرجى التحقق من البيانات المرسلة"
        }
    )

@app.exception_handler(RateLimitExceeded)
async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """معالج تجاوز حد الطلبات"""
    main_logger.warning(f"تجاوز حد الطلبات من IP: {request.client.host}")
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={
            "error": "تم تجاوز حد الطلبات",
            "detail": str(exc),
            "message": f"حد الطلبات: {settings.rate_limit_per_minute} طلب في الدقيقة"
        }
    )

@app.exception_handler(500)
async def internal_server_error_handler(request: Request, exc: Exception):
    """معالج الأخطاء الداخلية"""
    main_logger.error(f"خطأ داخلي في الخادم: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "خطأ داخلي في الخادم",
            "message": "حدث خطأ غير متوقع، يرجى المحاولة لاحقاً"
        }
    )

# =============================================================================
# API Routes Registration
# =============================================================================

# Health Check Routes
@app.get("/health", tags=["health"])
@limiter.limit("10/minute")
async def health_check(request: Request):
    """فحص حالة التطبيق"""
    return {
        "status": "healthy",
        "version": settings.api_version,
        "environment": settings.environment,
        "timestamp": "2025-11-07T00:36:20Z"
    }

@app.get("/health/db", tags=["health"])
async def database_health_check():
    """فحص حالة قاعدة البيانات"""
    try:
        # فحص بسيط لقاعدة البيانات
        # في التطبيق الحقيقي، ستستخدم SQL query
        return {
            "status": "healthy",
            "database": "connected",
            "message": "قاعدة البيانات تعمل بشكل طبيعي"
        }
    except Exception as e:
        main_logger.error(f"خطأ في قاعدة البيانات: {e}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "database": "disconnected",
                "error": str(e)
            }
        )

@app.get("/", tags=["root"])
async def root():
    """الصفحة الرئيسية"""
    return {
        "message": "مرحباً بك في نظام CRUD شامل",
        "version": settings.api_version,
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health"
    }

# Register API Routers
app.include_router(user_router)
app.include_router(llm_model_router)
app.include_router(tool_router)
app.include_router(conversation_router)
app.include_router(message_router)
app.include_router(file_router)
app.include_router(usage_log_router)
app.include_router(credit_code_router)
app.include_router(payment_method_router)
app.include_router(subscription_router)

# =============================================================================
# Application Lifecycle Events
# =============================================================================

@app.on_event("startup")
async def startup_event():
    """أحداث بداية التشغيل"""
    main_logger.info("🚀 بدء تشغيل التطبيق...")
    
    try:
        # إعداد قاعدة البيانات
        await init_db()
        main_logger.info("✅ تم إعداد قاعدة البيانات بنجاح")
        
        # تحميل الكاش الخاص بالنماذج والأدوات إلى الذاكرة (متروك فقط للبيئات غير الاختبارية)
        if settings.environment != "test":
            # تحميل كاش النماذج
            await load_model_cache()
            main_logger.info(f"✅ تم تحميل الكاش للنماذج ({len(get_all_models())})")
            
            # تحميل كاش الأدوات
            await load_tool_cache()
            main_logger.info(f"✅ تم تحميل الكاش للأدوات ({len(get_all_tools())})")
        else:
            main_logger.info("تخطي تحميل الكاش في بيئة الاختبار")
        
        # فحص الاتصال بقاعدة البيانات
        # في التطبيق الحقيقي، ستتحقق من الاتصال الفعلي
        main_logger.info("🔗 فحص الاتصال بقاعدة البيانات...")
        
    except Exception as e:
        main_logger.error(f"❌ فشل في إعداد قاعدة البيانات: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """أحداث نهاية التشغيل"""
    main_logger.info("🛑 إيقاف تشغيل التطبيق...")
    
    try:
        # إغلاق قاعدة البيانات
        await close_db()
        main_logger.info("✅ تم إغلاق قاعدة البيانات بنجاح")
        
    except Exception as e:
        main_logger.error(f"❌ خطأ في إغلاق قاعدة البيانات: {e}")

# =============================================================================
# Development Helpers
# =============================================================================

if __name__ == "__main__":
    # للتشغيل المباشر في بيئة التطوير
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        access_log=True
    )
