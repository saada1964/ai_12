from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from database.database import get_db
from crud.schemas.llm_model import (
    LLMModelCreate, LLMModelUpdate, LLMModelRead, LLMModelListResponse
)
from crud.operations import llm_model_crud
from core.logger import get_logger

logger = get_logger("LLMModelRouter")
router = APIRouter(prefix="/api/v1/models", tags=["llm-models"])

@router.get(
    "/",
    response_model=LLMModelListResponse,
    summary="الحصول على قائمة النماذج"
)
async def get_models(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    provider: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    active_only: bool = Query(True),
    db: AsyncSession = Depends(get_db)
):
    """استرجاع قائمة النماذج مع التصفية"""
    try:
        filters = {}
        if provider:
            filters["provider"] = provider
        if role:
            filters["role"] = role
        if active_only:
            filters["is_active"] = True
        
        models = await llm_model_crud.get_multi(
            session=db,
            skip=skip,
            limit=limit,
            filters=filters
        )
        
        total = await llm_model_crud.count(session=db, filters=filters)
        pages = (total + limit - 1) // limit
        
        return LLMModelListResponse(
            items=[LLMModelRead.from_orm(model) for model in models],
            total=total,
            page=skip // limit + 1,
            size=limit,
            pages=pages
        )
        
    except Exception as e:
        logger.error(f"خطأ في جلب النماذج: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("/{model_id}", response_model=LLMModelRead)
async def get_model(model_id: int, db: AsyncSession = Depends(get_db)):
    """الحصول على نموذج بالمعرف"""
    try:
        model = await llm_model_crud.get(session=db, id=model_id)
        if not model:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="النموذج غير موجود")
        return LLMModelRead.from_orm(model)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في جلب النموذج {model_id}: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.post("/", response_model=LLMModelRead, status_code=status.HTTP_201_CREATED)
async def create_model(model_data: LLMModelCreate, db: AsyncSession = Depends(get_db)):
    """إنشاء نموذج جديد"""
    try:
        # التحقق من عدم وجود النموذج
        existing = await llm_model_crud.get_by_name(session=db, name=model_data.name)
        if existing:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="اسم النموذج مستخدم بالفعل")
        
        new_model = await llm_model_crud.create(session=db, obj_data=model_data)
        return LLMModelRead.from_orm(new_model)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في إنشاء النموذج: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.put("/{model_id}", response_model=LLMModelRead)
async def update_model(model_id: int, model_update: LLMModelUpdate, db: AsyncSession = Depends(get_db)):
    """تحديث النموذج"""
    try:
        model = await llm_model_crud.get(session=db, id=model_id)
        if not model:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="النموذج غير موجود")
        
        # التحقق من عدم تعارض الأسماء
        if model_update.name and model_update.name != model.name:
            existing = await llm_model_crud.get_by_name(session=db, name=model_update.name)
            if existing:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="اسم النموذج مستخدم بالفعل")
        
        updated_model = await llm_model_crud.update(session=db, id=model_id, obj_data=model_update)
        return LLMModelRead.from_orm(updated_model)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في تحديث النموذج {model_id}: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.delete("/{model_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_model(model_id: int, db: AsyncSession = Depends(get_db)):
    """حذف النموذج"""
    try:
        success = await llm_model_crud.delete(session=db, id=model_id)
        if not success:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="النموذج غير موجود")
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في حذف النموذج {model_id}: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
