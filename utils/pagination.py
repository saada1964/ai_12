from typing import Any, Dict, List, Optional, TypeVar, Generic
from math import ceil
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, Select
from core.logger import get_logger

logger = get_logger("Pagination")

T = TypeVar('T')

class PaginationParams(BaseModel):
    """معاملات الترقيم"""
    skip: int = 0
    limit: int = 20
    sort_by: Optional[str] = None
    sort_order: str = "desc"  # asc or desc
    
    class Config:
        extra = "allow"

class PaginationInfo(BaseModel):
    """معلومات الترقيم"""
    total: int
    page: int
    size: int
    pages: int
    has_next: bool
    has_prev: bool
    next_page: Optional[int] = None
    prev_page: Optional[int] = None

class PaginatedResponse(BaseModel, Generic[T]):
    """استجابة مع ترقيم"""
    items: List[T]
    pagination: PaginationInfo
    
    class Config:
        arbitrary_types_allowed = True

class PaginationHelper:
    """مساعد الترقيم المتقدم"""
    
    @staticmethod
    def calculate_pages(total: int, size: int) -> int:
        """حساب عدد الصفحات"""
        return max(1, ceil(total / size)) if size > 0 else 0
    
    @staticmethod
    def validate_params(skip: int, limit: int, max_limit: int = 100) -> tuple:
        """التحقق من صحة المعاملات"""
        skip = max(0, skip)
        limit = max(1, min(limit, max_limit))
        return skip, limit
    
    @staticmethod
    def build_pagination_info(total: int, skip: int, limit: int) -> PaginationInfo:
        """بناء معلومات الترقيم"""
        pages = PaginationHelper.calculate_pages(total, limit)
        page = (skip // limit) + 1 if limit > 0 else 1
        
        return PaginationInfo(
            total=total,
            page=page,
            size=limit,
            pages=pages,
            has_next=page < pages,
            has_prev=page > 1,
            next_page=page + 1 if page < pages else None,
            prev_page=page - 1 if page > 1 else None
        )
    
    @staticmethod
    def add_pagination_to_query(
        query: Select, 
        skip: int = 0, 
        limit: int = 20,
        sort_by: Optional[str] = None,
        sort_order: str = "desc"
    ) -> Select:
        """إضافة الترقيم والترتيب للاستعلام"""
        query = query.offset(skip).limit(limit)
        
        if sort_by:
            # هنا يجب أن نضيف الترتيب حسب الحقل
            # في التطبيق الحقيقي، نحتاج لفحص وجود الحقل في النموذج
            if sort_order.lower() == "desc":
                query = query.order_by(func.desc(sort_by))
            else:
                query = query.order_by(func.asc(sort_by))
        
        return query
    
    @staticmethod
    async def paginate_query(
        session: AsyncSession,
        query: Select,
        skip: int = 0,
        limit: int = 20,
        sort_by: Optional[str] = None,
        sort_order: str = "desc"
    ) -> tuple[List[Any], PaginationInfo]:
        """تنفيذ استعلام مع ترقيم"""
        try:
            # التحقق من المعاملات
            skip, limit = PaginationHelper.validate_params(skip, limit)
            
            # إضافة الترقيم والترتيب
            paginated_query = PaginationHelper.add_pagination_to_query(
                query, skip, limit, sort_by, sort_order
            )
            
            # تنفيذ الاستعلام
            result = await session.execute(paginated_query)
            items = result.scalars().all()
            
            # عد العدد الإجمالي
            count_query = select(func.count()).select_from(query.subquery())
            count_result = await session.execute(count_query)
            total = count_result.scalar()
            
            # بناء معلومات الترقيم
            pagination_info = PaginationHelper.build_pagination_info(total, skip, limit)
            
            logger.info(f"تم جلب {len(items)} عنصر من أصل {total} عنصر")
            
            return items, pagination_info
            
        except Exception as e:
            logger.error(f"خطأ في الترقيم: {e}")
            raise

class AdvancedFilter:
    """تصفية متقدمة"""
    
    def __init__(self):
        self.filters: List[Dict[str, Any]] = []
    
    def add_filter(self, field: str, operator: str, value: Any):
        """إضافة فلتر"""
        self.filters.append({
            "field": field,
            "operator": operator,
            "value": value
        })
    
    def add_equals(self, field: str, value: Any):
        """إضافة فلتر يساوي"""
        self.add_filter(field, "eq", value)
    
    def add_not_equals(self, field: str, value: Any):
        """إضافة فلتر لا يساوي"""
        self.add_filter(field, "ne", value)
    
    def add_greater_than(self, field: str, value: Any):
        """إضافة فلتر أكبر من"""
        self.add_filter(field, "gt", value)
    
    def add_less_than(self, field: str, value: Any):
        """إضافة فلتر أصغر من"""
        self.add_filter(field, "lt", value)
    
    def add_contains(self, field: str, value: str):
        """إضافة فلتر يحتوي على"""
        self.add_filter(field, "contains", value)
    
    def add_starts_with(self, field: str, value: str):
        """إضافة فلتر يبدأ بـ"""
        self.add_filter(field, "startswith", value)
    
    def add_ends_with(self, field: str, value: str):
        """إضافة فلتر ينتهي بـ"""
        self.add_filter(field, "endswith", value)
    
    def add_in(self, field: str, values: List[Any]):
        """إضافة فلتر في قائمة"""
        self.add_filter(field, "in", values)
    
    def add_not_in(self, field: str, values: List[Any]):
        """إضافة فلتر ليس في قائمة"""
        self.add_filter(field, "notin", values)
    
    def add_between(self, field: str, min_value: Any, max_value: Any):
        """إضافة فلتر بين قيمتين"""
        self.add_filter(field, "between", [min_value, max_value])
    
    def add_is_null(self, field: str):
        """إضافة فلتر فارغ"""
        self.add_filter(field, "isnull", True)
    
    def add_not_null(self, field: str):
        """إضافة فلتر غير فارغ"""
        self.add_filter(field, "isnull", False)
    
    def to_sqlalchemy_conditions(self, model_class):
        """تحويل إلى شروط SQLAlchemy"""
        from sqlalchemy import and_, or_, func
        
        conditions = []
        
        for filter_config in self.filters:
            field = getattr(model_class, filter_config["field"], None)
            operator = filter_config["operator"]
            value = filter_config["value"]
            
            if field is None:
                continue
            
            if operator == "eq":
                conditions.append(field == value)
            elif operator == "ne":
                conditions.append(field != value)
            elif operator == "gt":
                conditions.append(field > value)
            elif operator == "gte":
                conditions.append(field >= value)
            elif operator == "lt":
                conditions.append(field < value)
            elif operator == "lte":
                conditions.append(field <= value)
            elif operator == "contains":
                conditions.append(field.ilike(f"%{value}%"))
            elif operator == "startswith":
                conditions.append(field.ilike(f"{value}%"))
            elif operator == "endswith":
                conditions.append(field.ilike(f"%{value}"))
            elif operator == "in":
                conditions.append(field.in_(value))
            elif operator == "notin":
                conditions.append(~field.in_(value))
            elif operator == "between":
                conditions.append(field.between(value[0], value[1]))
            elif operator == "isnull":
                if value:
                    conditions.append(field.is_(None))
                else:
                    conditions.append(field.isnot(None))
        
        return conditions

class SearchHelper:
    """مساعد البحث"""
    
    @staticmethod
    def build_search_query(
        query: str, 
        search_fields: List[str],
        model_class
    ) -> List:
        """بناء استعلام البحث"""
        from sqlalchemy import or_, func
        
        if not query or not search_fields:
            return []
        
        conditions = []
        for field_name in search_fields:
            field = getattr(model_class, field_name, None)
            if field is not None:
                conditions.append(field.ilike(f"%{query}%"))
        
        return [or_(*conditions)] if conditions else []

class SortingHelper:
    """مساعد الترتيب"""
    
    @staticmethod
    def build_sorting(
        sort_by: Optional[str],
        sort_order: str,
        model_class
    ):
        """بناء ترتيب"""
        from sqlalchemy import desc, asc
        
        if not sort_by or not hasattr(model_class, sort_by):
            return []
        
        field = getattr(model_class, sort_by)
        if sort_order.lower() == "desc":
            return [desc(field)]
        else:
            return [asc(field)]

# مثال على استخدام
async def paginate_model(
    session: AsyncSession,
    model_class,
    filters: Optional[AdvancedFilter] = None,
    search_query: Optional[str] = None,
    search_fields: Optional[List[str]] = None,
    skip: int = 0,
    limit: int = 20,
    sort_by: Optional[str] = None,
    sort_order: str = "desc"
) -> PaginatedResponse:
    """ترقيم نموذج بشكل عام"""
    
    # بناء الاستعلام الأساسي
    query = select(model_class)
    
    # إضافة الفلاتر
    if filters:
        conditions = filters.to_sqlalchemy_conditions(model_class)
        if conditions:
            query = query.where(*conditions)
    
    # إضافة البحث
    if search_query and search_fields:
        search_conditions = SearchHelper.build_search_query(
            search_query, search_fields, model_class
        )
        if search_conditions:
            query = query.where(*search_conditions)
    
    # تنفيذ الترقيم
    try:
        items, pagination_info = await PaginationHelper.paginate_query(
            session=session,
            query=query,
            skip=skip,
            limit=limit,
            sort_by=sort_by,
            sort_order=sort_order
        )
        
        return PaginatedResponse(
            items=items,
            pagination=pagination_info
        )
        
    except Exception as e:
        logger.error(f"خطأ في ترقيم النموذج {model_class.__name__}: {e}")
        raise

# تصدير
__all__ = [
    "PaginationParams",
    "PaginationInfo", 
    "PaginatedResponse",
    "PaginationHelper",
    "AdvancedFilter",
    "SearchHelper",
    "SortingHelper",
    "paginate_model"
]
