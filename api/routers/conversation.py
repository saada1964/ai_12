from datetime import datetime
import json
import asyncio
from fastapi import APIRouter, Depends, HTTPException, Query, status, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional, Dict, Any, AsyncGenerator
from database.database import get_db
from crud.schemas.conversation import (
    ConversationCreate, ConversationUpdate, ConversationRead, ConversationListResponse
)
from crud.schemas.chat import ChatRequest, ChatResponse
from crud.schemas.message import MessageCreate
from crud.operations import conversation_crud, message_crud, tool_crud
from core.logger import get_logger
from core.tool_cache import get_active_tools
from core.chat.manager import ChatManager
from core.prompts import (
    PLANNER_PROMPT_TEMPLATE,
    FINAL_ANSWER_PROMPT_TEMPLATE,
    CRITIC_PROMPT_TEMPLATE,
    BOT_PERSONA
)

logger = get_logger("ConversationRouter")
router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])

@router.get("/", response_model=ConversationListResponse)
async def get_conversations(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    user_id: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """استرجاع قائمة المحادثات"""
    try:
        filters = {}
        if user_id:
            filters["user_id"] = user_id
        
        conversations = await conversation_crud.get_multi(
            session=db,
            skip=skip,
            limit=limit,
            filters=filters
        )
        
        total = await conversation_crud.count(session=db, filters=filters)
        pages = (total + limit - 1) // limit
        
        return ConversationListResponse(
            items=[ConversationRead.from_orm(conv) for conv in conversations],
            total=total,
            page=skip // limit + 1,
            size=limit,
            pages=pages
        )
        
    except Exception as e:
        logger.error(f"خطأ في جلب المحادثات: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("/{conversation_id}", response_model=ConversationRead)
async def get_conversation(conversation_id: int, db: AsyncSession = Depends(get_db)):
    """الحصول على محادثة بالمعرف"""
    try:
        conversation = await conversation_crud.get(session=db, id=conversation_id)
        if not conversation:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="المحادثة غير موجودة")
        return ConversationRead.from_orm(conversation)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في جلب المحادثة {conversation_id}: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.post("/", response_model=ConversationRead, status_code=status.HTTP_201_CREATED)
async def create_conversation(conv_data: ConversationCreate, db: AsyncSession = Depends(get_db)):
    """إنشاء محادثة جديدة"""
    try:
        new_conv = await conversation_crud.create(session=db, obj_data=conv_data)
        return ConversationRead.from_orm(new_conv)
        
    except Exception as e:
        logger.error(f"خطأ في إنشاء المحادثة: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.put("/{conversation_id}", response_model=ConversationRead)
async def update_conversation(conversation_id: int, conv_update: ConversationUpdate, db: AsyncSession = Depends(get_db)):
    """تحديث المحادثة"""
    try:
        conversation = await conversation_crud.get(session=db, id=conversation_id)
        if not conversation:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="المحادثة غير موجودة")
        
        updated_conv = await conversation_crud.update(session=db, id=conversation_id, obj_data=conv_update)
        return ConversationRead.from_orm(updated_conv)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في تحديث المحادثة {conversation_id}: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

async def stream_chat_response(
    chat_manager: ChatManager,
    request: ChatRequest,
    conversation_id: int,
    db: AsyncSession
) -> AsyncGenerator[str, None]:
    """
    توليد الاستجابة المتدفقة للمحادثة.
    يستخدم SSE (Server-Sent Events) لإرسال الأحداث المختلفة للعميل.
    """
    try:
        async def send_event(event_type: str, data: Dict[str, Any]):
            """إرسال حدث SSE"""
            event_data = {
                "type": event_type,
                "data": data,
                "timestamp": datetime.now().isoformat()
            }
            yield f"data: {json.dumps(event_data)}\n\n"
            await asyncio.sleep(0)  # السماح بمعالجة الأحداث الأخرى

        # 1. إرسال حدث بدء المعالجة
        async for event in send_event("start", {"conversation_id": conversation_id}):
            yield event

        # 2. معالجة المحادثة
        async for event_type, event_data in chat_manager.process_chat_stream(
            query=request.query,
            user_profile=request.user_profile,
            conversation_summary=request.conversation_summary,
            conversation_history=request.conversation_history
        ):
            async for event in send_event(event_type, event_data):
                yield event

        # 3. حفظ الرسالة النهائية في قاعدة البيانات
        # سيتم تنفيذه عند استلام حدث "final_answer"

    except Exception as e:
        # إرسال حدث خطأ
        error_data = {"error": str(e)}
        async for event in send_event("error", error_data):
            yield event

@router.post("/chat/stream")
async def stream_chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db)
) -> StreamingResponse:
    """
    معالجة طلب المحادثة مع دعم الاستجابة المتدفقة (SSE).
    يرسل أحداث مختلفة للعميل أثناء معالجة الطلب:
    - start: بدء المعالجة
    - planning: مرحلة التخطيط
    - executing: تنفيذ أداة
    - thinking: تفكير وتحليل
    - token: جزء من الإجابة النهائية
    - final: اكتمال المعالجة
    - error: حدوث خطأ
    """
    try:
        # 1. إعداد/استرجاع المحادثة
        conversation = None
        if request.conversation_id:
            conversation = await conversation_crud.get(db, request.conversation_id)
            if not conversation:
                raise HTTPException(status.HTTP_404_NOT_FOUND, detail="المحادثة غير موجودة")
        else:
            # إنشاء محادثة جديدة
            conv_data = ConversationCreate(
                user_id=request.user_id,
                title="محادثة جديدة"
            )
            conversation = await conversation_crud.create(db, conv_data)

        # 2. إنشاء مدير المحادثة
        chat_manager = ChatManager()

        # 3. إعداد استجابة SSE
        return StreamingResponse(
            stream_chat_response(chat_manager, request, conversation.id, db),
            media_type="text/event-stream"
        )

    except Exception as e:
        logger.error(f"خطأ في بدء المحادثة المتدفقة: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """معالجة طلب المحادثة باستخدام نظام التخطيط والتنفيذ"""
    try:
        # 1. إعداد المحادثة
        conversation = None
        if request.conversation_id:
            conversation = await conversation_crud.get(db, request.conversation_id)
            if not conversation:
                raise HTTPException(status.HTTP_404_NOT_FOUND, detail="المحادثة غير موجودة")
        else:
            # إنشاء محادثة جديدة
            conv_data = ConversationCreate(
                user_id=request.user_id,
                title="محادثة جديدة"  # يمكن تحديثه لاحقاً بناءً على السياق
            )
            conversation = await conversation_crud.create(db, conv_data)

        # 2. إعداد سياق الأدوات
        tools = get_active_tools()
        tools_description = "\n".join([
            f"- {tool['name']}: {tool['description']}"
            for tool in tools.values()
        ])

        # 3. تجهيز موجه المخطط
        planning_prompt = PLANNER_PROMPT_TEMPLATE.format(
            bot_persona=BOT_PERSONA,
            current_time=datetime.now().isoformat(),
            tools_description=tools_description,
            user_profile=request.user_profile,
            conversation_summary=request.conversation_summary,
            conversation_history=request.conversation_history,
            user_query=request.query
        )

        # 4. استدعاء المخطط (LLM)
        # TODO: تنفيذ استدعاء نموذج LLM هنا
        plan = {}  # سيتم استبداله باستدعاء حقيقي للنموذج

        # 5. نقد وتحسين الخطة
        critic_prompt = CRITIC_PROMPT_TEMPLATE.format(
            user_query=request.query,
            original_plan=plan
        )
        # TODO: تنفيذ استدعاء الناقد هنا
        
        # 6. تنفيذ الخطة وجمع النتائج
        tool_results = {}  # سيتم ملؤها بنتائج تنفيذ الأدوات
        tools_used = []  # تتبع الأدوات المستخدمة

        # 7. صياغة الإجابة النهائية
        final_prompt = FINAL_ANSWER_PROMPT_TEMPLATE.format(
            bot_persona=BOT_PERSONA,
            current_time=datetime.now().isoformat(),
            user_query=request.query,
            tool_outputs_context=tool_results
        )
        # TODO: تنفيذ استدعاء صائغ الإجابة النهائية هنا
        final_answer = "سيتم استبدال هذا بإجابة حقيقية"

        # 8. حفظ الرسالة
        message_data = MessageCreate(
            conversation_id=conversation.id,
            user_id=request.user_id,
            role="assistant",
            content=final_answer
        )
        await message_crud.create(db, message_data)

        # 9. تحديث ملخص المحادثة في الخلفية
        background_tasks.add_task(
            conversation_crud.update,
            db,
            conversation.id,
            {"summary": "تحديث الملخص..."}  # سيتم تنفيذ توليد الملخص لاحقاً
        )

        return ChatResponse(
            conversation_id=conversation.id,
            response=final_answer,
            updated_user_profile=request.user_profile,  # سيتم تحديثه إذا تم تغيير الذاكرة
            tokens_used=0,  # سيتم حسابه
            cost_usd=0.0,  # سيتم حسابه
            tools_used=tools_used
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في معالجة المحادثة: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(conversation_id: int, db: AsyncSession = Depends(get_db)):
    """حذف المحادثة"""
    try:
        success = await conversation_crud.delete(session=db, id=conversation_id)
        if not success:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="المحادثة غير موجودة")
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطأ في حذف المحادثة {conversation_id}: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
