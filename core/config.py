from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
import os
from dotenv import load_dotenv
load_dotenv(".env")



class Settings(BaseSettings):
    """إعدادات التطبيق"""
    
    # Database
    database_url: str = Field(..., description="رابط قاعدة البيانات")
    database_url_sync: Optional[str] = Field(default=None, description="رابط قاعدة البيانات المتزامن")
    
    # Security
    secret_key: str = Field(..., description="مفتاح الأمان")
    algorithm: str = Field(default="HS256", description="خوارزمية التشفير")
    access_token_expire_minutes: int = Field(default=30, description="انتهاء صلاحية رمز الوصول بالدقائق")
    refresh_token_expire_days: int = Field(default=7, description="انتهاء صلاحية رمز التحديث بالأيام")
    
    # API
    api_title: str = Field(default="نظام CRUD شامل", description="عنوان API")
    api_version: str = Field(default="1.0.0", description="إصدار API")
    api_description: str = Field(default="نظام CRUD شامل باستخدام FastAPI و PostgreSQL", description="وصف API")
    
    # CORS
    allowed_origins: list[str] = Field(default=["*"], description="المصادر المسموحة")
    
    # Rate Limiting
    rate_limit_per_minute: int = Field(default=60, description="حد الطلبات في الدقيقة")
    rate_limit_per_hour: int = Field(default=1000, description="حد الطلبات في الساعة")
    
    # Logging
    log_level: str = Field(default="INFO", description="مستوى السجلات")
    log_file: str = Field(default="logs/app.log", description="ملف السجلات")
    
    # Pagination
    default_page_size: int = Field(default=20, description="حجم الصفحة الافتراضي")
    max_page_size: int = Field(default=100, description="الحد الأقصى لحجم الصفحة")
    
    # Environment
    environment: str = Field(default="development", description="بيئة التشغيل")
    debug: bool = Field(default=False, description="وضع التطوير")
    
    # Redis (for caching and rate limiting)
    redis_url: Optional[str] = Field(default=None, description="رابط Redis")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

# إنشاء إعدادات التطبيق
settings = Settings()
