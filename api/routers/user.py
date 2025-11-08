from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from database.database import get_db
from crud.schemas.user import (
    UserCreate, UserUpdate, UserRead, UserListResponse, 
    UserProfile, UserStats
)
from crud.operations import user_crud
from core.logger import get_logger

logger = get_logger("UserRouter")
router = APIRouter(prefix="/api/v1/users", tags=["users"])

@router.get(
    "/",
    response_model=UserListResponse,
    summary="الحصول على قائمة المستخدمين",
    description="استرجاع قائمة المستخدمين مع إمكانية الترقيم والتصفية"
)
async def get_users(
    skip: int = Query(0, ge=0, description="عدد العناصر المتجاهلة"),
    limit: int = Query(20, ge=1, le=100, description="عدد العناصر المرجعة"),
    search: Optional[str] = Query(None, description="البحث في اسم المستخدم أو البريد الإلكتروني"),
    is_active: Optional[bool] = Query(None, description="تصفية حسب حالة النشاط"),
    sort_by: str = Query("id", description="ترتيب حسب"),
    sort_order: str = Query("desc", regex="^(asc|desc)$", description="ترتيب تصاعدي أو تنازلي"),
    db: AsyncSession = Depends(get_db)
):
    """
    استرجاع قائمة المستخدمين مع خيارات متقدمة للتصفية والبحث والترقيم.
    
    - **skip**: عدد العناصر التي يجب تجاهلها
    - **limit**: عدد العناصر المرجعة (الحد الأقصى 100)
    - **search**: البحث في اسم المستخدم أو البريد الإلكتروني
    - **is_active**: تصفية المستخدمين النشطين أو غير النشطين
    - **sort_by**: الحقل المرتب حسبه (id, username, email, balance, created_at)
    - **sort_order**: ترتيب تصاعدي (asc) أو تنازلي (desc)
    """
    try:
        # بناء الفلاتر
        filters = {}
        if is_active is not None:
            filters["is_active"] = is_active
        
        # البحث
        users = []
        total = 0
        
        if search:
            # البحث النصي
            users = await user_crud.search_users(
                session=db,
                search_term=search,
                skip=skip,
                limit=limit
            )
            # تقدير العدد الإجمالي للبحث
            # في التطبيق الحقيقي قد نحتاج index search
            total = len(users) + skip  # تقدير بسيط
        else:
            # استخدام الفلاتر والترقيم
            users = await user_crud.get_multi(
                session=db,
                skip=skip,
                limit=limit,
                filters=filters,
                order_by=sort_by,
                ascending=sort_order == "asc"
            )
            total = await user_crud.count(session=db, filters=filters)
        
        # تحويل النتائج
        user_reads = [UserRead.from_orm(user) for user in users]
        
        # حساب الصفحات
        pages = (total + limit - 1) // limit if limit > 0 else 0
        
        return UserListResponse(
            items=user_reads,
            total=total,
            page=skip // limit + 1 if limit > 0 else 1,
            size=limit,
            pages=pages
        )
        
    except Exception as e:
        logger.error(f"خطأ في جلب المستخدمين: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"خطأ في جلب المستخدمين: {str(e)}"
        )

@router.get(
    "/{user_id}",
    response_model=UserRead,
    summary="الحصول على مستخدم بالمعرف",
    description="استرجاع معلومات مستخدم محدد بالمعرف"
)
async def get_user(
    user_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    استرجاع معلومات مستخدم محدد بالمعرف.
    
    - **user_id**: معرف المستخدم
    """
    try:
        user = await user_crud.get(session=db, id=user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"المستخدم بالمعرف {user_id} غير موجود"
            )
        
        return UserRead.from_orm(user)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في جلب المستخدم {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"خطأ في جلب المستخدم: {str(e)}"
        )

@router.post(
    "/",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="إنشاء مستخدم جديد",
    description="إنشاء حساب مستخدم جديد"
)
async def create_user(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    إنشاء مستخدم جديد.
    
    - **username**: اسم المستخدم (مطلوب، فريد)
    - **email**: البريد الإلكتروني (مطلوب، فريد)
    - **hashed_password**: كلمة المرور المشفرة (مطلوبة)
    - **balance**: الرصيد الأولي (افتراضي: 100000)
    - **is_active**: حالة النشاط (افتراضي: نشط)
    - **memory_profile**: ملف الذاكرة (افتراضي: فارغ)
    """
    try:
        # التحقق من عدم وجود اسم المستخدم
        existing_user = await user_crud.get_by_username(session=db, username=user_data.username)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="اسم المستخدم مستخدم بالفعل"
            )
        
        # التحقق من عدم وجود البريد الإلكتروني
        existing_email = await user_crud.get_by_email(session=db, email=user_data.email)
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="البريد الإلكتروني مستخدم بالفعل"
            )
        
        # إنشاء المستخدم
        new_user = await user_crud.create(session=db, obj_data=user_data)
        return UserRead.from_orm(new_user)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في إنشاء المستخدم: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"خطأ في إنشاء المستخدم: {str(e)}"
        )

@router.put(
    "/{user_id}",
    response_model=UserRead,
    summary="تحديث بيانات المستخدم",
    description="تحديث معلومات مستخدم موجود"
)
async def update_user(
    user_id: int,
    user_update: UserUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    تحديث بيانات مستخدم موجود.
    
    جميع الحقول اختيارية ويمكن تحديث أي منها:
    - **username**: اسم المستخدم
    - **email**: البريد الإلكتروني
    - **balance**: الرصيد
    - **is_active**: حالة النشاط
    - **memory_profile**: ملف الذاكرة
    """
    try:
        # التحقق من وجود المستخدم
        existing_user = await user_crud.get(session=db, id=user_id)
        if not existing_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"المستخدم بالمعرف {user_id} غير موجود"
            )
        
        # التحقق من عدم تعارض أسماء المستخدمين
        if user_update.username and user_update.username != existing_user.username:
            username_exists = await user_crud.get_by_username(session=db, username=user_update.username)
            if username_exists:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="اسم المستخدم مستخدم بالفعل"
                )
        
        # التحقق من عدم تعارض البريد الإلكتروني
        if user_update.email and user_update.email != existing_user.email:
            email_exists = await user_crud.get_by_email(session=db, email=user_update.email)
            if email_exists:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="البريد الإلكتروني مستخدم بالفعل"
                )
        
        # تحديث المستخدم
        updated_user = await user_crud.update(session=db, id=user_id, obj_data=user_update)
        return UserRead.from_orm(updated_user)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في تحديث المستخدم {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"خطأ في تحديث المستخدم: {str(e)}"
        )

@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="حذف المستخدم",
    description="حذف مستخدم نهائياً من النظام"
)
async def delete_user(
    user_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    حذف مستخدم نهائياً من النظام.
    
    - **user_id**: معرف المستخدم
    """
    try:
        # التحقق من وجود المستخدم
        existing_user = await user_crud.get(session=db, id=user_id)
        if not existing_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"المستخدم بالمعرف {user_id} غير موجود"
            )
        
        # حذف المستخدم
        success = await user_crud.delete(session=db, id=user_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="فشل في حذف المستخدم"
            )
        
        return None  # لا يتم إرجاع محتوى عند النجاح
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في حذف المستخدم {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"خطأ في حذف المستخدم: {str(e)}"
        )

@router.get(
    "/{user_id}/profile",
    response_model=UserProfile,
    summary="الحصول على ملف المستخدم",
    description="استرجاع ملف المستخدم مع الإحصائيات"
)
async def get_user_profile(
    user_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    استرجاع ملف المستخدم الكامل مع الإحصائيات.
    
    - **user_id**: معرف المستخدم
    """
    try:
        user = await user_crud.get(session=db, id=user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"المستخدم بالمعرف {user_id} غير موجود"
            )
        
        # الحصول على الإحصائيات
        stats = await user_crud.get_user_stats(session=db, user_id=user_id)
        
        return UserProfile(
            id=user.id,
            username=user.username,
            email=user.email,
            balance=user.balance,
            total_conversations=stats["total_conversations"],
            total_files=stats["total_files"],
            total_messages=stats["total_messages"],
            is_active=user.is_active,
            created_at=user.created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في جلب ملف المستخدم {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"خطأ في جلب ملف المستخدم: {str(e)}"
        )

@router.post(
    "/{user_id}/balance/increment",
    response_model=UserRead,
    summary="زيادة رصيد المستخدم",
    description="زيادة رصيد المستخدم بمقدار محدد"
)
async def increment_balance(
    user_id: int,
    amount: int = Query(..., gt=0, description="المبلغ المراد إضافته"),
    db: AsyncSession = Depends(get_db)
):
    """
    زيادة رصيد المستخدم بمقدار محدد.
    
    - **user_id**: معرف المستخدم
    - **amount**: المبلغ المراد إضافته
    """
    try:
        user = await user_crud.increment_balance(session=db, user_id=user_id, amount=amount)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"المستخدم بالمعرف {user_id} غير موجود"
            )
        
        return UserRead.from_orm(user)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في زيادة رصيد المستخدم {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"خطأ في زيادة الرصيد: {str(e)}"
        )

@router.post(
    "/{user_id}/balance/decrement",
    response_model=UserRead,
    summary="تقليل رصيد المستخدم",
    description="تقليل رصيد المستخدم بمقدار محدد"
)
async def decrement_balance(
    user_id: int,
    amount: int = Query(..., gt=0, description="المبلغ المراد خصمه"),
    db: AsyncSession = Depends(get_db)
):
    """
    تقليل رصيد المستخدم بمقدار محدد.
    
    - **user_id**: معرف المستخدم
    - **amount**: المبلغ المراد خصمه
    """
    try:
        user = await user_crud.decrement_balance(session=db, user_id=user_id, amount=amount)
        if not user:
            # قد يكون المستخدم غير موجود أو رصيد غير كافي
            # نحتاج لفحص السبب
            existing_user = await user_crud.get(session=db, id=user_id)
            if not existing_user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"المستخدم بالمعرف {user_id} غير موجود"
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="الرصيد غير كافي"
                )
        
        return UserRead.from_orm(user)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في تقليل رصيد المستخدم {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"خطأ في تقليل الرصيد: {str(e)}"
        )
