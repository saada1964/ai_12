from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from sqlalchemy import exc
from typing import Any, Dict, Optional
import traceback
from datetime import datetime
from core.logger import get_logger

logger = get_logger("ErrorHandler")

class BaseAPIException(Exception):
    """استثناء أساسي للـ API"""
    
    def __init__(
        self, 
        message: str, 
        code: str = "API_ERROR", 
        status_code: int = 400,
        details: Optional[Any] = None
    ):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details
        super().__init__(self.message)

class ValidationError(BaseAPIException):
    """خطأ في التحقق من البيانات"""
    
    def __init__(self, message: str, field: str = None, details: Any = None):
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            status_code=422,
            details=details
        )
        self.field = field

class NotFoundError(BaseAPIException):
    """العنصر غير موجود"""
    
    def __init__(self, resource: str, resource_id: Any = None):
        message = f"{resource}"
        if resource_id:
            message += f" بالمعرف {resource_id}"
        message += " غير موجود"
        
        super().__init__(
            message=message,
            code="NOT_FOUND",
            status_code=404
        )

class UnauthorizedError(BaseAPIException):
    """غير مصرح"""
    
    def __init__(self, message: str = "غير مصرح لك بالوصول"):
        super().__init__(
            message=message,
            code="UNAUTHORIZED",
            status_code=401
        )

class ForbiddenError(BaseAPIException):
    """ممنوع"""
    
    def __init__(self, message: str = "غير مسموح لك بتنفيذ هذا الإجراء"):
        super().__init__(
            message=message,
            code="FORBIDDEN",
            status_code=403
        )

class ConflictError(BaseAPIException):
    """تضارب في البيانات"""
    
    def __init__(self, message: str, field: str = None):
        super().__init__(
            message=message,
            code="CONFLICT",
            status_code=409,
            details={"field": field} if field else None
        )

class DatabaseError(BaseAPIException):
    """خطأ في قاعدة البيانات"""
    
    def __init__(self, original_error: Exception):
        message = "خطأ في قاعدة البيانات"
        
        # تحديد نوع الخطأ
        if isinstance(original_error, IntegrityError):
            message = "خطأ في تكامل البيانات"
            code = "INTEGRITY_ERROR"
            status_code = 409
        else:
            code = "DATABASE_ERROR"
            status_code = 500
            logger.error(f"خطأ في قاعدة البيانات: {original_error}")
        
        super().__init__(
            message=message,
            code=code,
            status_code=status_code,
            details={"original_error": str(original_error)}
        )

class RateLimitError(BaseAPIException):
    """تجاوز حد الطلبات"""
    
    def __init__(self, limit: int, period: str = "minute"):
        message = f"تم تجاوز حد الطلبات: {limit} طلب في {period}"
        super().__init__(
            message=message,
            code="RATE_LIMIT_EXCEEDED",
            status_code=429
        )

class InternalServerError(BaseAPIException):
    """خطأ داخلي في الخادم"""
    
    def __init__(self, original_error: Exception = None):
        message = "حدث خطأ داخلي في الخادم"
        details = None
        
        if original_error:
            details = {
                "error_type": type(original_error).__name__,
                "error_message": str(original_error),
                "traceback": traceback.format_exc()
            }
            logger.error(f"خطأ داخلي: {original_error}")
        
        super().__init__(
            message=message,
            code="INTERNAL_SERVER_ERROR",
            status_code=500,
            details=details
        )

class ErrorHandler:
    """معالج الأخطاء"""
    
    @staticmethod
    def format_error_response(exception: BaseAPIException) -> Dict[str, Any]:
        """تنسيق استجابة الخطأ"""
        return {
            "success": False,
            "error": {
                "code": exception.code,
                "message": exception.message,
                "timestamp": datetime.now().isoformat(),
                "details": exception.details
            }
        }
    
    @staticmethod
    def handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        """معالج أخطاء HTTP"""
        error_mapping = {
            400: "طلب غير صحيح",
            401: "غير مصرح",
            403: "ممنوع",
            404: "غير موجود",
            405: "طريقة غير مسموحة",
            409: "تضارب في البيانات",
            422: "بيانات غير صحيحة",
            429: "تم تجاوز حد الطلبات",
            500: "خطأ داخلي في الخادم",
            502: "خطأ في البوابة",
            503: "خدمة غير متاحة"
        }
        
        message = error_mapping.get(exc.status_code, "حدث خطأ")
        
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error": {
                    "code": f"HTTP_{exc.status_code}",
                    "message": exc.detail or message,
                    "timestamp": datetime.now().isoformat()
                }
            }
        )
    
    @staticmethod
    def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        """معالج أخطاء التحقق من البيانات"""
        logger.warning(f"خطأ في التحقق: {exc}")
        
        return JSONResponse(
            status_code=422,
            content={
                "success": False,
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "بيانات غير صحيحة",
                    "details": exc.errors(),
                    "timestamp": datetime.now().isoformat()
                }
            }
        )
    
    @staticmethod
    def handle_database_error(request: Request, exc: Exception) -> JSONResponse:
        """معالج أخطاء قاعدة البيانات"""
        if isinstance(exc, SQLAlchemyError):
            database_error = DatabaseError(exc)
            return JSONResponse(
                status_code=database_error.status_code,
                content=ErrorHandler.format_error_response(database_error)
            )
        
        internal_error = InternalServerError(exc)
        return JSONResponse(
            status_code=500,
            content=ErrorHandler.format_error_response(internal_error)
        )
    
    @staticmethod
    def handle_generic_error(request: Request, exc: Exception) -> JSONResponse:
        """معالج الأخطاء العامة"""
        logger.error(f"خطأ عام: {exc}", exc_info=True)
        
        internal_error = InternalServerError(exc)
        return JSONResponse(
            status_code=500,
            content=ErrorHandler.format_error_response(internal_error)
        )
    
    @staticmethod
    def register_exception_handlers(app):
        """تسجيل معالجات الأخطاء"""
        
        @app.exception_handler(HTTPException)
        async def http_exception_handler(request: Request, exc: HTTPException):
            return ErrorHandler.handle_http_exception(request, exc)
        
        @app.exception_handler(RequestValidationError)
        async def validation_exception_handler(request: Request, exc: RequestValidationError):
            return ErrorHandler.handle_validation_error(request, exc)
        
        @app.exception_handler(SQLAlchemyError)
        async def database_exception_handler(request: Request, exc: SQLAlchemyError):
            return ErrorHandler.handle_database_error(request, exc)
        
        @app.exception_handler(Exception)
        async def generic_exception_handler(request: Request, exc: Exception):
            return ErrorHandler.handle_generic_error(request, exc)

# دوال مساعدة لإنشاء الأخطاء
def create_validation_error(message: str, field: str = None, details: Any = None) -> ValidationError:
    """إنشاء خطأ تحقق"""
    return ValidationError(message=message, field=field, details=details)

def create_not_found_error(resource: str, resource_id: Any = None) -> NotFoundError:
    """إنشاء خطأ عدم وجود"""
    return NotFoundError(resource=resource, resource_id=resource_id)

def create_unauthorized_error(message: str = None) -> UnauthorizedError:
    """إنشاء خطأ عدم تصريح"""
    return UnauthorizedError(message=message)

def create_forbidden_error(message: str = None) -> ForbiddenError:
    """إنشاء خطأ منع"""
    return ForbiddenError(message=message)

def create_conflict_error(message: str, field: str = None) -> ConflictError:
    """إنشاء خطأ تضارب"""
    return ConflictError(message=message, field=field)

def create_rate_limit_error(limit: int, period: str = "minute") -> RateLimitError:
    """إنشاء خطأ تجاوز الحد"""
    return RateLimitError(limit=limit, period=period)

# تصدير
__all__ = [
    # Exceptions
    "BaseAPIException",
    "ValidationError",
    "NotFoundError", 
    "UnauthorizedError",
    "ForbiddenError",
    "ConflictError",
    "DatabaseError",
    "RateLimitError",
    "InternalServerError",
    
    # Error Handler
    "ErrorHandler",
    
    # Helper Functions
    "create_validation_error",
    "create_not_found_error",
    "create_unauthorized_error", 
    "create_forbidden_error",
    "create_conflict_error",
    "create_rate_limit_error"
]
