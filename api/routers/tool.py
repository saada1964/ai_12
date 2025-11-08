from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from database.database import get_db
from crud.schemas.tool import ToolCreate, ToolUpdate, ToolRead, ToolListResponse
from crud.operations import tool_crud
from core.logger import get_logger

logger = get_logger("ToolRouter")
router = APIRouter(prefix="/api/v1/tools", tags=["tools"])

@router.get("/", response_model=ToolListResponse)
async def get_tools(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    active_only: bool = Query(True),
    db: AsyncSession = Depends(get_db)
):
    """استرجاع قائمة الأدوات"""
    try:
        filters = {"is_active": True} if active_only else {}
        
        tools = await tool_crud.get_multi(
            session=db,
            skip=skip,
            limit=limit,
            filters=filters
        )
        
        total = await tool_crud.count(session=db, filters=filters)
        pages = (total + limit - 1) // limit
        
        return ToolListResponse(
            items=[ToolRead.from_orm(tool) for tool in tools],
            total=total,
            page=skip // limit + 1,
            size=limit,
            pages=pages
        )
        
    except Exception as e:
        logger.error(f"خطأ في جلب الأدوات: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("/{tool_id}", response_model=ToolRead)
async def get_tool(tool_id: int, db: AsyncSession = Depends(get_db)):
    """الحصول على أداة بالمعرف"""
    try:
        tool = await tool_crud.get(session=db, id=tool_id)
        if not tool:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="الأداة غير موجودة")
        return ToolRead.from_orm(tool)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في جلب الأداة {tool_id}: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.post("/", response_model=ToolRead, status_code=status.HTTP_201_CREATED)
async def create_tool(tool_data: ToolCreate, db: AsyncSession = Depends(get_db)):
    """إنشاء أداة جديدة"""
    try:
        existing = await tool_crud.get_by_name(session=db, name=tool_data.name)
        if existing:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="اسم الأداة مستخدم بالفعل")
        
        new_tool = await tool_crud.create(session=db, obj_data=tool_data)
        return ToolRead.from_orm(new_tool)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في إنشاء الأداة: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.put("/{tool_id}", response_model=ToolRead)
async def update_tool(tool_id: int, tool_update: ToolUpdate, db: AsyncSession = Depends(get_db)):
    """تحديث الأداة"""
    try:
        tool = await tool_crud.get(session=db, id=tool_id)
        if not tool:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="الأداة غير موجودة")
        
        if tool_update.name and tool_update.name != tool.name:
            existing = await tool_crud.get_by_name(session=db, name=tool_update.name)
            if existing:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="اسم الأداة مستخدم بالفعل")
        
        updated_tool = await tool_crud.update(session=db, id=tool_id, obj_data=tool_update)
        return ToolRead.from_orm(updated_tool)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في تحديث الأداة {tool_id}: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.delete("/{tool_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tool(tool_id: int, db: AsyncSession = Depends(get_db)):
    """حذف الأداة"""
    try:
        success = await tool_crud.delete(session=db, id=tool_id)
        if not success:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="الأداة غير موجودة")
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في حذف الأداة {tool_id}: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
