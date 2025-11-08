from typing import List, Any, Dict, Optional, Union, TypeVar, Generic
from datetime import datetime, date, time, timedelta
import re
import string
import secrets
from decimal import Decimal
from urllib.parse import urlparse
import hashlib
import uuid

T = TypeVar('T')

class PaginationHelper:
    """مساعد الترقيم والفلترة"""
    
    @staticmethod
    def calculate_pages(total: int, size: int) -> int:
        """حساب عدد الصفحات"""
        return (total + size - 1) // size if size > 0 else 0
    
    @staticmethod
    def validate_pagination(skip: int, limit: int, max_limit: int = 100) -> tuple:
        """التحقق من صحة الترقيم"""
        skip = max(0, skip)
        limit = max(1, min(limit, max_limit))
        return skip, limit
    
    @staticmethod
    def get_pagination_info(skip: int, limit: int, total: int) -> Dict[str, Any]:
        """معلومات الترقيم"""
        skip, limit = PaginationHelper.validate_pagination(skip, limit)
        pages = PaginationHelper.calculate_pages(total, limit)
        current_page = (skip // limit) + 1 if limit > 0 else 1
        
        return {
            "total": total,
            "page": current_page,
            "size": limit,
            "pages": pages,
            "skip": skip,
            "has_next": current_page < pages,
            "has_prev": current_page > 1
        }

class ResponseFormatter:
    """منسق الاستجابات"""
    
    @staticmethod
    def success(
        data: Any = None, 
        message: str = "تم بنجاح",
        meta: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """استجابة نجاح"""
        response = {
            "success": True,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
        
        if data is not None:
            response["data"] = data
        
        if meta:
            response["meta"] = meta
        
        return response
    
    @staticmethod
    def error(
        message: str = "حدث خطأ",
        code: str = "ERROR",
        status_code: int = 400,
        details: Optional[Any] = None
    ) -> Dict[str, Any]:
        """استجابة خطأ"""
        response = {
            "success": False,
            "error": {
                "code": code,
                "message": message,
                "timestamp": datetime.now().isoformat()
            }
        }
        
        if details:
            response["error"]["details"] = details
        
        return response
    
    @staticmethod
    def paginated_response(
        items: List[Any],
        total: int,
        skip: int,
        limit: int,
        message: str = "تم بنجاح"
    ) -> Dict[str, Any]:
        """استجابة مع ترقيم"""
        pagination_info = PaginationHelper.get_pagination_info(skip, limit, total)
        
        return ResponseFormatter.success(
            data=items,
            message=message,
            meta=pagination_info
        )

class ValidationHelper:
    """مساعد التحقق من البيانات"""
    
    @staticmethod
    def is_valid_email(email: str) -> bool:
        """التحقق من صحة البريد الإلكتروني"""
        # أساس التحقق بواسطة regex
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            return False

        # فحص إضافي: لا نسمح بنقاط متتالية في الجزء المحلي، ولا بنقطة في البداية أو النهاية
        try:
            local_part, domain_part = email.rsplit("@", 1)
        except ValueError:
            return False

        if ".." in local_part:
            return False
        if local_part.startswith(".") or local_part.endswith("."):
            return False

        # تحقق بسيط من عدم وجود نقاط متتالية في النطاق
        if ".." in domain_part:
            return False

        return True
    
    @staticmethod
    def is_valid_username(username: str, min_length: int = 3, max_length: int = 50) -> bool:
        """التحقق من صحة اسم المستخدم"""
        if len(username) < min_length or len(username) > max_length:
            return False
        
        # يسمح بالأحرف والأرقام والشرطة والشرطة السفلية
        pattern = r'^[a-zA-Z0-9_-]+$'
        return bool(re.match(pattern, username))
    
    @staticmethod
    def is_strong_password(password: str, min_length: int = 8) -> Dict[str, bool]:
        """التحقق من قوة كلمة المرور"""
        result = {
            "is_valid": len(password) >= min_length,
            "has_uppercase": bool(re.search(r'[A-Z]', password)),
            "has_lowercase": bool(re.search(r'[a-z]', password)),
            "has_digit": bool(re.search(r'\d', password)),
            "has_special": bool(re.search(r'[!@#$%^&*(),.?":{}|<>]', password))
        }
        result["is_strong"] = all(result.values())
        return result
    
    @staticmethod
    def is_valid_url(url: str) -> bool:
        """التحقق من صحة الرابط"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """تنظيف اسم الملف"""
        # إزالة الأحرف غير المسموحة
        sanitized = re.sub(r'[^\w\-_.]', '_', filename)
        # الحد من الطول
        return sanitized[:255]

class SecurityHelper:
    """مساعد الأمان"""
    
    @staticmethod
    def generate_api_key(prefix: str = "sk", length: int = 32) -> str:
        """إنشاء API Key"""
        return f"{prefix}-{secrets.token_hex(length)}"
    
    @staticmethod
    def generate_session_id() -> str:
        """إنشاء معرف جلسة"""
        return str(uuid.uuid4())
    
    @staticmethod
    def hash_password(password: str, salt: Optional[str] = None) -> tuple:
        """تشفير كلمة المرور"""
        if salt is None:
            salt = secrets.token_hex(16)
        
        salted_password = password + salt
        password_hash = hashlib.sha256(salted_password.encode()).hexdigest()
        
        return password_hash, salt
    
    @staticmethod
    def verify_password(password: str, password_hash: str, salt: str) -> bool:
        """التحقق من كلمة المرور"""
        calculated_hash, _ = SecurityHelper.hash_password(password, salt)
        return calculated_hash == password_hash
    
    @staticmethod
    def generate_token(secret_key: str, payload: Dict, expires_in: int = 3600) -> str:
        """إنشاء JWT Token (مبسطة)"""
        import base64
        import json
        import time
        
        header = {"alg": "HS256", "typ": "JWT"}
        
        now = int(time.time())
        payload.update({
            "iat": now,
            "exp": now + expires_in
        })
        
        # Encode parts
        header_encoded = base64.urlsafe_b64encode(
            json.dumps(header).encode()
        ).decode().rstrip('=')
        
        payload_encoded = base64.urlsafe_b64encode(
            json.dumps(payload).encode()
        ).decode().rstrip('=')
        
        # Create signature
        message = f"{header_encoded}.{payload_encoded}"
        signature = hashlib.sha256(
            (message + secret_key).encode()
        ).hexdigest()
        
        return f"{header_encoded}.{payload_encoded}.{signature}"

class DateTimeHelper:
    """مساعد التاريخ والوقت"""
    
    @staticmethod
    def now_utc() -> datetime:
        """الوقت الحالي UTC"""
        return datetime.utcnow()
    
    @staticmethod
    def to_utc(dt: datetime) -> datetime:
        """تحويل إلى UTC"""
        if dt.tzinfo is None:
            return dt
        return dt.astimezone(datetime.utcnow().astimezone().tzinfo).replace(tzinfo=None)
    
    @staticmethod
    def from_utc(dt: datetime) -> datetime:
        """من UTC"""
        return dt
    
    @staticmethod
    def add_hours(dt: datetime, hours: int) -> datetime:
        """إضافة ساعات"""
        return dt + timedelta(hours=hours)
    
    @staticmethod
    def add_days(dt: datetime, days: int) -> datetime:
        """إضافة أيام"""
        return dt + timedelta(days=days)
    
    @staticmethod
    def is_expired(dt: datetime) -> bool:
        """فحص انتهاء الصلاحية"""
        return dt < DateTimeHelper.now_utc()

class DataHelper:
    """مساعد البيانات"""
    
    @staticmethod
    def clean_dict(data: Dict) -> Dict:
        """تنظيف القاموس من القيم الفارغة"""
        return {k: v for k, v in data.items() if v is not None}
    
    @staticmethod
    def flatten_dict(data: Dict, parent_key: str = '', sep: str = '.') -> Dict:
        """تسطيح القاموس"""
        items = []
        for k, v in data.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(DataHelper.flatten_dict(v, new_key, sep).items())
            else:
                items.append((new_key, v))
        return dict(items)
    
    @staticmethod
    def compare_dicts(dict1: Dict, dict2: Dict) -> Dict[str, str]:
        """مقارنة قاموسين"""
        changes = {}
        
        all_keys = set(dict1.keys()) | set(dict2.keys())
        
        for key in all_keys:
            val1 = dict1.get(key, '<missing>')
            val2 = dict2.get(key, '<missing>')
            
            if val1 != val2:
                changes[key] = {'old': val1, 'new': val2}
        
        return changes

class StringHelper:
    """مساعد النصوص"""
    
    @staticmethod
    def generate_random_string(length: int = 10) -> str:
        """إنشاء نص عشوائي"""
        return ''.join(secrets.choice(string.ascii_letters + string.digits) 
                      for _ in range(length))
    
    @staticmethod
    def slugify(text: str) -> str:
        """تحويل النص إلى slug"""
        text = re.sub(r'[^\w\s-]', '', text)
        text = re.sub(r'[\s_-]+', '-', text)
        return text.strip('-').lower()
    
    @staticmethod
    def truncate(text: str, length: int = 100, suffix: str = '...') -> str:
        """اقتطاع النص"""
        if len(text) <= length:
            return text
        return text[:length - len(suffix)] + suffix

class NumberHelper:
    """مساعد الأرقام"""
    
    @staticmethod
    def format_currency(amount: Union[int, float, Decimal], 
                       currency: str = "USD", 
                       locale: str = "en_US") -> str:
        """تنسيق العملة"""
        try:
            from locale import currency as locale_currency
            return locale_currency(float(amount), grouping=True, international=True)
        except ImportError:
            return f"{amount:.2f} {currency}"
    
    @staticmethod
    def format_number(number: Union[int, float], 
                     decimals: int = 2) -> str:
        """تنسيق الرقم"""
        return f"{number:,.{decimals}f}"
    
    @staticmethod
    def safe_divide(numerator: Union[int, float], 
                   denominator: Union[int, float], 
                   default: Union[int, float] = 0) -> Union[int, float]:
        """قسمة آمنة"""
        try:
            return numerator / denominator if denominator != 0 else default
        except (TypeError, ValueError):
            return default

class FileHelper:
    """مساعد الملفات"""
    
    @staticmethod
    def get_file_extension(filename: str) -> str:
        """الحصول على امتداد الملف"""
        return filename.split('.')[-1].lower() if '.' in filename else ''
    
    @staticmethod
    def get_file_size_human(size_bytes: int) -> str:
        """الحصول على حجم الملف بصيغة قابلة للقراءة"""
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024
            i += 1
        
        return f"{size_bytes:.1f} {size_names[i]}"
    
    @staticmethod
    def is_image_file(filename: str) -> bool:
        """فحص إذا كان ملف صورة"""
        image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg'}
        return FileHelper.get_file_extension(filename) in image_extensions

# تصدير جميع المساعدات
__all__ = [
    "PaginationHelper",
    "ResponseFormatter", 
    "ValidationHelper",
    "SecurityHelper",
    "DateTimeHelper",
    "DataHelper",
    "StringHelper",
    "NumberHelper",
    "FileHelper"
]
