from fastapi import Request, Response, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
from core.logger import get_logger
import jwt
from datetime import datetime, timedelta
from typing import Optional, Callable
import secrets

logger = get_logger("AuthMiddleware")

# Security
security = HTTPBearer()

# مفتاح التوقيع (في التطبيق الحقيقي، يجب تخزينه بشكل آمن)
SECRET_KEY = "your-secret-key-here-change-in-production"
ALGORITHM = "HS256"

class AuthMiddleware:
    """ميدلوير المصادقة والتفويض"""
    
    def __init__(self):
        self.enabled = True  # يمكن تعطيله في التطوير
    
    async def __call__(self, request: Request, call_next: Callable):
        """تنفيذ الميدلوير"""
        if not self.enabled:
            return await call_next(request)
        
        # bypass health checks
        if request.url.path in ["/health", "/health/db", "/", "/docs", "/redoc", "/openapi.json"]:
            return await call_next(request)
        
        # التحقق من API Key
        try:
            # محاولة قراءة API Key من header
            auth_header = request.headers.get("Authorization")
            api_key = request.headers.get("X-API-Key")
            
            if api_key:
                # استخدام API Key
                if not self.validate_api_key(api_key):
                    return JSONResponse(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        content={
                            "error": "API Key غير صحيح",
                            "message": "يرجى تقديم API Key صحيح"
                        }
                    )
            elif auth_header and auth_header.startswith("Bearer "):
                # استخدام JWT Token
                token = auth_header.split(" ")[1]
                if not self.validate_jwt_token(token):
                    return JSONResponse(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        content={
                            "error": "رمز الوصول غير صحيح",
                            "message": "يرجى تقديم رمز وصول صحيح"
                        }
                    )
            else:
                # لا يوجد توثيق
                if not self.is_public_endpoint(request.url.path):
                    return JSONResponse(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        content={
                            "error": "مطلوب توثيق",
                            "message": "يرجى تقديم API Key أو رمز وصول"
                        }
                    )
        
        except Exception as e:
            logger.error(f"خطأ في ميدلوير التوثيق: {e}")
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": "خطأ في التوثيق",
                    "message": "حدث خطأ في عملية التوثيق"
                }
            )
        
        # إضافة معلومات المستخدم للـ request state
        request.state.user_id = self.get_user_from_token(request.headers.get("Authorization"))
        
        return await call_next(request)
    
    def validate_api_key(self, api_key: str) -> bool:
        """التحقق من API Key"""
        # في التطبيق الحقيقي، ستحقق من قاعدة البيانات
        valid_api_keys = [
            "sk-test-123456789",
            "sk-dev-abcdef123456",
            "sk-admin-789xyz456"
        ]
        return api_key in valid_api_keys
    
    def validate_jwt_token(self, token: str) -> bool:
        """التحقق من JWT Token"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            # التحقق من انتهاء الصلاحية
            exp = payload.get("exp")
            if exp and datetime.fromtimestamp(exp) < datetime.now():
                return False
            return True
        except jwt.InvalidTokenError:
            return False
    
    def is_public_endpoint(self, path: str) -> bool:
        """فحص النقاط العامة التي لا تتطلب توثيق"""
        public_endpoints = [
            "/api/v1/models",
            "/api/v1/tools",
        ]
        return path in public_endpoints
    
    def get_user_from_token(self, auth_header: str) -> Optional[int]:
        """استخراج معرف المستخدم من التوكين"""
        if not auth_header or not auth_header.startswith("Bearer "):
            return None
        
        try:
            token = auth_header.split(" ")[1]
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            return payload.get("user_id")
        except:
            return None

# إنشاء instance
auth_middleware = AuthMiddleware()

# دوال مساعدة
def create_jwt_token(user_id: int, expires_delta: Optional[timedelta] = None) -> str:
    """إنشاء JWT Token"""
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=24)
    
    to_encode = {
        "user_id": user_id,
        "exp": expire,
        "iat": datetime.utcnow()
    }
    
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def generate_api_key() -> str:
    """إنشاء API Key جديد"""
    return f"sk-{secrets.token_hex(16)}"

# Service
class AuthService:
    """خدمة المصادقة والتفويض"""
    
    @staticmethod
    async def authenticate_user(db, username: str, password: str):
        """مصادقة المستخدم"""
        # في التطبيق الحقيقي، ستحقق من كلمة المرور المشفرة
        # هذه دالة مبسطة للعرض التوضيحي
        return username == "admin" and password == "admin123"
    
    @staticmethod
    async def create_access_token(user_id: int) -> dict:
        """إنشاء رمز الوصول"""
        access_token_expires = timedelta(hours=24)
        refresh_token_expires = timedelta(days=7)
        
        access_token = create_jwt_token(
            user_id=user_id, 
            expires_delta=access_token_expires
        )
        
        refresh_token = create_jwt_token(
            user_id=user_id, 
            expires_delta=refresh_token_expires
        )
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": access_token_expires.total_seconds()
        }

# تصدير
__all__ = ["auth_middleware", "AuthService", "create_jwt_token", "generate_api_key"]
