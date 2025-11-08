from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from models.models import User, ActiveSession
from crud.schemas.user import UserCreate, UserUpdate, UserRead
from crud.operations.base_crud import BaseCRUD
from core.logger import get_logger

logger = get_logger("UserCRUD")

class UserCRUD(BaseCRUD[User, UserCreate, UserUpdate]):
    """CRUD operations لـ User"""
    
    def __init__(self):
        super().__init__(User)
    
    async def get_by_email(self, session: AsyncSession, email: str) -> Optional[User]:
        """الحصول على مستخدم بالبريد الإلكتروني"""
        try:
            result = await session.execute(select(User).where(User.email == email))
            user = result.scalar_one_or_none()
            
            if user:
                logger.info(f"تم العثور على المستخدم بالبريد الإلكتروني: {email}")
            else:
                logger.warning(f"لم يتم العثور على مستخدم بالبريد الإلكتروني: {email}")
            
            return user
            
        except Exception as e:
            logger.error(f"خطأ في الحصول على مستخدم بالبريد الإلكتروني {email}: {e}")
            raise
    
    async def get_by_username(self, session: AsyncSession, username: str) -> Optional[User]:
        """الحصول على مستخدم باسم المستخدم"""
        try:
            result = await session.execute(select(User).where(User.username == username))
            user = result.scalar_one_or_none()
            
            if user:
                logger.info(f"تم العثور على المستخدم باسم: {username}")
            else:
                logger.warning(f"لم يتم العثور على مستخدم باسم: {username}")
            
            return user
            
        except Exception as e:
            logger.error(f"خطأ في الحصول على مستخدم باسم {username}: {e}")
            raise
    
    async def get_active_users(
        self, 
        session: AsyncSession,
        skip: int = 0,
        limit: int = 100
    ) -> List[User]:
        """الحصول على المستخدمين النشطين"""
        try:
            result = await session.execute(
                select(User)
                .where(User.is_active == True)
                .offset(skip)
                .limit(limit)
                .order_by(User.created_at.desc())
            )
            users = result.scalars().all()
            
            logger.info(f"تم الحصول على {len(users)} مستخدم نشط")
            return users
            
        except Exception as e:
            logger.error(f"خطأ في الحصول على المستخدمين النشطين: {e}")
            raise
    
    async def search_users(
        self,
        session: AsyncSession,
        search_term: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[User]:
        """البحث في المستخدمين"""
        try:
            search_condition = or_(
                User.username.ilike(f"%{search_term}%"),
                User.email.ilike(f"%{search_term}%")
            )
            
            result = await session.execute(
                select(User)
                .where(search_condition)
                .offset(skip)
                .limit(limit)
                .order_by(User.created_at.desc())
            )
            users = result.scalars().all()
            
            logger.info(f"تم العثور على {len(users)} مستخدم في البحث عن: {search_term}")
            return users
            
        except Exception as e:
            logger.error(f"خطأ في البحث عن المستخدمين بـ: {search_term}: {e}")
            raise
    
    async def get_users_by_balance_range(
        self,
        session: AsyncSession,
        min_balance: int,
        max_balance: int,
        skip: int = 0,
        limit: int = 100
    ) -> List[User]:
        """الحصول على المستخدمين بنطاق رصيد محدد"""
        try:
            result = await session.execute(
                select(User)
                .where(and_(User.balance >= min_balance, User.balance <= max_balance))
                .offset(skip)
                .limit(limit)
                .order_by(User.balance.desc())
            )
            users = result.scalars().all()
            
            logger.info(f"تم الحصول على {len(users)} مستخدم في نطاق الرصيد: {min_balance}-{max_balance}")
            return users
            
        except Exception as e:
            logger.error(f"خطأ في الحصول على المستخدمين بنطاق رصيد {min_balance}-{max_balance}: {e}")
            raise
    
    async def update_balance(
        self,
        session: AsyncSession,
        user_id: int,
        new_balance: int
    ) -> Optional[User]:
        """تحديث رصيد المستخدم"""
        try:
            result = await session.execute(
                update(User)
                .where(User.id == user_id)
                .values(balance=new_balance, updated_at=func.now())
                .returning(User)
            )
            user = result.scalar_one_or_none()
            
            if user:
                await session.commit()
                logger.info(f"تم تحديث رصيد المستخدم {user_id} إلى: {new_balance}")
            else:
                logger.warning(f"لم يتم العثور على المستخدم {user_id}")
            
            return user
            
        except Exception as e:
            logger.error(f"خطأ في تحديث رصيد المستخدم {user_id}: {e}")
            await session.rollback()
            raise
    
    async def increment_balance(
        self,
        session: AsyncSession,
        user_id: int,
        amount: int
    ) -> Optional[User]:
        """زيادة رصيد المستخدم"""
        try:
            result = await session.execute(
                select(User).where(User.id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if user:
                user.balance += amount
                await session.commit()
                await session.refresh(user)
                logger.info(f"تم زيادة رصيد المستخدم {user_id} بـ {amount}")
                return user
            else:
                logger.warning(f"لم يتم العثور على المستخدم {user_id}")
                return None
                
        except Exception as e:
            logger.error(f"خطأ في زيادة رصيد المستخدم {user_id}: {e}")
            await session.rollback()
            raise
    
    async def decrement_balance(
        self,
        session: AsyncSession,
        user_id: int,
        amount: int
    ) -> Optional[User]:
        """تقليل رصيد المستخدم"""
        try:
            result = await session.execute(
                select(User).where(User.id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if user:
                if user.balance >= amount:
                    user.balance -= amount
                    await session.commit()
                    await session.refresh(user)
                    logger.info(f"تم تقليل رصيد المستخدم {user_id} بـ {amount}")
                    return user
                else:
                    logger.warning(f"رصيد غير كافي للمستخدم {user_id}")
                    return None
            else:
                logger.warning(f"لم يتم العثور على المستخدم {user_id}")
                return None
                
        except Exception as e:
            logger.error(f"خطأ في تقليل رصيد المستخدم {user_id}: {e}")
            await session.rollback()
            raise
    
    async def get_user_stats(self, session: AsyncSession, user_id: int) -> Dict[str, Any]:
        """الحصول على إحصائيات المستخدم"""
        try:
            # عدد المحادثات
            conversation_count = await session.execute(
                select(func.count(User.conversations))
                .where(User.id == user_id)
            )
            
            # عدد الرسائل
            message_count = await session.execute(
                select(func.count(User.messages))
                .where(User.id == user_id)
            )
            
            # عدد الملفات
            file_count = await session.execute(
                select(func.count(User.files))
                .where(User.id == user_id)
            )
            
            # الجلسات النشطة
            active_sessions = await session.execute(
                select(func.count(User.active_sessions))
                .where(and_(User.id == user_id, User.active_sessions.any(ActiveSession.is_active == True)))
            )
            
            stats = {
                "total_conversations": conversation_count.scalar() or 0,
                "total_messages": message_count.scalar() or 0,
                "total_files": file_count.scalar() or 0,
                "active_sessions": active_sessions.scalar() or 0
            }
            
            logger.info(f"تم الحصول على إحصائيات المستخدم {user_id}")
            return stats
            
        except Exception as e:
            logger.error(f"خطأ في الحصول على إحصائيات المستخدم {user_id}: {e}")
            raise

# تصدير instance
user_crud = UserCRUD()
