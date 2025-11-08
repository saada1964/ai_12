from typing import Generic, TypeVar, Type, List, Optional, Dict, Any, Union
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, func, and_, or_, desc, asc
from sqlalchemy.orm import selectinload
from models.models import Base
from core.logger import get_logger
import asyncio

logger = get_logger("CRUD")

# Type variables
ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType")
UpdateSchemaType = TypeVar("UpdateSchemaType")
FilterType = Optional[Dict[str, Any]]

class BaseCRUD(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    """
    كلاس قاعدة للـ CRUD operations
    """
    
    def __init__(self, model: Type[ModelType]):
        self.model = model
        self.logger = get_logger(f"CRUD_{model.__name__}")
    
    async def create(self, session: AsyncSession, obj_data: CreateSchemaType) -> ModelType:
        """إنشاء عنصر جديد"""
        try:
            # تحويل Pydantic model إلى SQLAlchemy model
            obj_data_dict = obj_data.dict(exclude_unset=True) if hasattr(obj_data, 'dict') else obj_data
            
            db_obj = self.model(**obj_data_dict)
            session.add(db_obj)
            await session.commit()
            await session.refresh(db_obj)
            
            self.logger.info(f"تم إنشاء {self.model.__name__} بنجاح: {db_obj.id}")
            return db_obj
            
        except Exception as e:
            self.logger.error(f"خطأ في إنشاء {self.model.__name__}: {e}")
            await session.rollback()
            raise
    
    async def get(self, session: AsyncSession, id: int) -> Optional[ModelType]:
        """الحصول على عنصر بالمعرف"""
        try:
            result = await session.execute(select(self.model).where(self.model.id == id))
            db_obj = result.scalar_one_or_none()
            
            if db_obj:
                self.logger.info(f"تم العثور على {self.model.__name__} بالمعرف: {id}")
            else:
                self.logger.warning(f"لم يتم العثور على {self.model.__name__} بالمعرف: {id}")
            
            return db_obj
            
        except Exception as e:
            self.logger.error(f"خطأ في الحصول على {self.model.__name__} بالمعرف {id}: {e}")
            raise
    
    async def get_multi(
        self, 
        session: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        filters: FilterType = None,
        order_by: str = "id",
        ascending: bool = True,
        joins: Optional[List] = None
    ) -> List[ModelType]:
        """الحصول على قائمة عناصر مع التصفية والترقيم"""
        try:
            query = select(self.model)
            
            # إضافة joins إذا طُلب
            if joins:
                for join_config in joins:
                    if isinstance(join_config, str):
                        # إضافة relationship loading
                        query = query.options(selectinload(getattr(self.model, join_config)))
                    elif isinstance(join_config, dict):
                        # مخصص join
                        pass
            
            # إضافة فلاتر
            if filters:
                conditions = []
                for key, value in filters.items():
                    if hasattr(self.model, key):
                        if isinstance(value, list):
                            conditions.append(getattr(self.model, key).in_(value))
                        elif isinstance(value, dict):
                            # معقدة أكثر (GT, LT, etc.)
                            for operator, op_value in value.items():
                                if operator == "gt":
                                    conditions.append(getattr(self.model, key) > op_value)
                                elif operator == "lt":
                                    conditions.append(getattr(self.model, key) < op_value)
                                elif operator == "gte":
                                    conditions.append(getattr(self.model, key) >= op_value)
                                elif operator == "lte":
                                    conditions.append(getattr(self.model, key) <= op_value)
                                elif operator == "ne":
                                    conditions.append(getattr(self.model, key) != op_value)
                                elif operator == "like":
                                    conditions.append(getattr(self.model, key).ilike(f"%{op_value}%"))
                        else:
                            conditions.append(getattr(self.model, key) == value)
                
                if conditions:
                    query = query.where(and_(*conditions) if len(conditions) > 1 else conditions[0])
            
            # إضافة ترتيب
            if hasattr(self.model, order_by):
                order_field = getattr(self.model, order_by)
                if ascending:
                    query = query.order_by(asc(order_field))
                else:
                    query = query.order_by(desc(order_field))
            
            # إضافة تخطي وحد
            query = query.offset(skip).limit(limit)
            
            result = await session.execute(query)
            db_objects = result.scalars().all()
            
            self.logger.info(f"تم الحصول على {len(db_objects)} عنصر من {self.model.__name__}")
            return db_objects
            
        except Exception as e:
            self.logger.error(f"خطأ في الحصول على قائمة {self.model.__name__}: {e}")
            raise
    
    async def update(
        self, 
        session: AsyncSession, 
        id: int, 
        obj_data: UpdateSchemaType
    ) -> Optional[ModelType]:
        """تحديث عنصر"""
        try:
            # الحصول على العنصر الحالي
            db_obj = await self.get(session, id)
            if not db_obj:
                return None
            
            # تحديث البيانات
            update_data = obj_data.dict(exclude_unset=True) if hasattr(obj_data, 'dict') else obj_data
            
            for field, value in update_data.items():
                if hasattr(db_obj, field):
                    setattr(db_obj, field, value)
            
            await session.commit()
            await session.refresh(db_obj)
            
            self.logger.info(f"تم تحديث {self.model.__name__} بالمعرف: {id}")
            return db_obj
            
        except Exception as e:
            self.logger.error(f"خطأ في تحديث {self.model.__name__} بالمعرف {id}: {e}")
            await session.rollback()
            raise
    
    async def delete(self, session: AsyncSession, id: int) -> bool:
        """حذف عنصر"""
        try:
            db_obj = await self.get(session, id)
            if not db_obj:
                return False
            
            await session.delete(db_obj)
            await session.commit()
            
            self.logger.info(f"تم حذف {self.model.__name__} بالمعرف: {id}")
            return True
            
        except Exception as e:
            self.logger.error(f"خطأ في حذف {self.model.__name__} بالمعرف {id}: {e}")
            await session.rollback()
            raise
    
    async def count(
        self, 
        session: AsyncSession, 
        filters: FilterType = None
    ) -> int:
        """عد العناصر"""
        try:
            query = select(func.count(self.model.id))
            
            # إضافة فلاتر
            if filters:
                conditions = []
                for key, value in filters.items():
                    if hasattr(self.model, key):
                        if isinstance(value, list):
                            conditions.append(getattr(self.model, key).in_(value))
                        else:
                            conditions.append(getattr(self.model, key) == value)
                
                if conditions:
                    query = query.where(and_(*conditions) if len(conditions) > 1 else conditions[0])
            
            result = await session.execute(query)
            count = result.scalar()
            
            self.logger.info(f"عدد {self.model.__name__}: {count}")
            return count
            
        except Exception as e:
            self.logger.error(f"خطأ في عد {self.model.__name__}: {e}")
            raise
    
    async def exists(self, session: AsyncSession, id: int) -> bool:
        """فحص وجود العنصر"""
        try:
            result = await session.execute(
                select(func.count(self.model.id)).where(self.model.id == id)
            )
            count = result.scalar()
            return count > 0
            
        except Exception as e:
            self.logger.error(f"خطأ في فحص وجود {self.model.__name__} بالمعرف {id}: {e}")
            raise
    
    async def bulk_create(
        self, 
        session: AsyncSession, 
        obj_data_list: List[CreateSchemaType]
    ) -> List[ModelType]:
        """إنشاء عدة عناصر"""
        try:
            db_objects = []
            for obj_data in obj_data_list:
                obj_data_dict = obj_data.dict(exclude_unset=True) if hasattr(obj_data, 'dict') else obj_data
                db_obj = self.model(**obj_data_dict)
                db_objects.append(db_obj)
            
            session.add_all(db_objects)
            await session.commit()
            
            for db_obj in db_objects:
                await session.refresh(db_obj)
            
            self.logger.info(f"تم إنشاء {len(db_objects)} عنصر من {self.model.__name__}")
            return db_objects
            
        except Exception as e:
            self.logger.error(f"خطأ في إنشاء عدة عناصر من {self.model.__name__}: {e}")
            await session.rollback()
            raise
    
    async def bulk_delete(self, session: AsyncSession, ids: List[int]) -> int:
        """حذف عدة عناصر"""
        try:
            result = await session.execute(
                delete(self.model).where(self.model.id.in_(ids))
            )
            await session.commit()
            
            deleted_count = result.rowcount
            self.logger.info(f"تم حذف {deleted_count} عنصر من {self.model.__name__}")
            return deleted_count
            
        except Exception as e:
            self.logger.error(f"خطأ في حذف عدة عناصر من {self.model.__name__}: {e}")
            await session.rollback()
            raise
