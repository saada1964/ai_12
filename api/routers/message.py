from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from database.database import get_db
from crud.schemas.message import MessageCreate, MessageUpdate, MessageRead, MessageListResponse
from crud.operations import message_crud
from core.logger import get_logger

logger = get_logger("MessageRouter")
router = APIRouter(prefix="/api/v1/messages", tags=["messages"])

@router.get("/", response_model=MessageListResponse)
async def get_messages(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    conversation_id: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """استرجاع قائمة الرسائل"""
    try:
        filters = {}
        if conversation_id:
            filters["conversation_id"] = conversation_id
        
        messages = await message_crud.get_multi(
            session=db,
            skip=skip,
            limit=limit,
            filters=filters
        )
        
        total = await message_crud.count(session=db, filters=filters)
        pages = (total + limit - 1) // limit
        
        return MessageListResponse(
            items=[MessageRead.from_orm(msg) for msg in messages],
            total=total,
            page=skip // limit + 1,
            size=limit,
            pages=pages
        )
        
    except Exception as e:
        logger.error(f"خطأ في جلب الرسائل: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("/{message_id}", response_model=MessageRead)
async def get_message(message_id: int, db: AsyncSession = Depends(get_db)):
    """الحصول على رسالة بالمعرف"""
    try:
        message = await message_crud.get(session=db, id=message_id)
        if not message:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="الرسالة غير موجودة")
        return MessageRead.from_orm(message)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في جلب الرسالة {message_id}: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.post("/", response_model=MessageRead, status_code=status.HTTP_201_CREATED)
async def create_message(msg_data: MessageCreate, db: AsyncSession = Depends(get_db)):
    """إنشاء رسالة جديدة"""
    try:
        new_msg = await message_crud.create(session=db, obj_data=msg_data)
        return MessageRead.from_orm(new_msg)
        
    except Exception as e:
        logger.error(f"خطأ في إنشاء الرسالة: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.put("/{message_id}", response_model=MessageRead)
async def update_message(message_id: int, msg_update: MessageUpdate, db: AsyncSession = Depends(get_db)):
    """تحديث الرسالة"""
    try:
        message = await message_crud.get(session=db, id=message_id)
        if not message:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="الرسالة غير موجودة")
        
        updated_msg = await message_crud.update(session=db, id=message_id, obj_data=msg_update)
        return MessageRead.from_orm(updated_msg)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في تحديث الرسالة {message_id}: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.delete("/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_message(message_id: int, db: AsyncSession = Depends(get_db)):
    """حذف الرسالة"""
    try:
        success = await message_crud.delete(session=db, id=message_id)
        if not success:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="الرسالة غير موجودة")
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في حذف الرسالة {message_id}: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
