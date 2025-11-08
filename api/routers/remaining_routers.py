# باقي Routers المبسطة
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from database.database import get_db
from crud.schemas.file import FileCreate, FileUpdate, FileRead, FileListResponse
from crud.schemas.file_chunk import FileChunkCreate, FileChunkUpdate, FileChunkRead, FileChunkListResponse
from crud.schemas.usage_log import UsageLogCreate, UsageLogUpdate, UsageLogRead, UsageLogListResponse
from crud.schemas.credit_code import CreditCodeCreate, CreditCodeUpdate, CreditCodeRead, CreditCodeListResponse
from crud.schemas.credit_transaction import CreditTransactionCreate, CreditTransactionUpdate, CreditTransactionRead, CreditTransactionListResponse
from crud.schemas.payment_method import PaymentMethodCreate, PaymentMethodUpdate, PaymentMethodRead, PaymentMethodListResponse
from crud.schemas.payment_record import PaymentRecordCreate, PaymentRecordUpdate, PaymentRecordRead, PaymentRecordListResponse
from crud.schemas.subscription import SubscriptionCreate, SubscriptionUpdate, SubscriptionRead, SubscriptionListResponse
from crud.operations import file_crud, file_chunk_crud, usage_log_crud, credit_code_crud, credit_transaction_crud, payment_method_crud, payment_record_crud, subscription_crud
from core.logger import get_logger

logger = get_logger("RemainingRouters")

# File Router
file_router = APIRouter(prefix="/api/v1/files", tags=["files"])

@file_router.get("/", response_model=FileListResponse)
async def get_files(skip: int = 0, limit: int = 100, user_id: Optional[int] = None, db: AsyncSession = Depends(get_db)):
    filters = {"user_id": user_id} if user_id else {}
    files = await file_crud.get_multi(session=db, skip=skip, limit=limit, filters=filters)
    total = await file_crud.count(session=db, filters=filters)
    pages = (total + limit - 1) // limit
    
    return FileListResponse(
        items=[FileRead.from_orm(file) for file in files],
        total=total,
        page=skip // limit + 1,
        size=limit,
        pages=pages
    )

@file_router.get("/{file_id}", response_model=FileRead)
async def get_file(file_id: int, db: AsyncSession = Depends(get_db)):
    file = await file_crud.get(session=db, id=file_id)
    if not file:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="الملف غير موجود")
    return FileRead.from_orm(file)

@file_router.post("/", response_model=FileRead, status_code=status.HTTP_201_CREATED)
async def create_file(file_data: FileCreate, db: AsyncSession = Depends(get_db)):
    new_file = await file_crud.create(session=db, obj_data=file_data)
    return FileRead.from_orm(new_file)

@file_router.put("/{file_id}", response_model=FileRead)
async def update_file(file_id: int, file_update: FileUpdate, db: AsyncSession = Depends(get_db)):
    file = await file_crud.get(session=db, id=file_id)
    if not file:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="الملف غير موجود")
    updated_file = await file_crud.update(session=db, id=file_id, obj_data=file_update)
    return FileRead.from_orm(updated_file)

@file_router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(file_id: int, db: AsyncSession = Depends(get_db)):
    success = await file_crud.delete(session=db, id=file_id)
    if not success:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="الملف غير موجود")
    return None

# UsageLog Router
usage_log_router = APIRouter(prefix="/api/v1/usage-logs", tags=["usage-logs"])

@usage_log_router.get("/", response_model=UsageLogListResponse)
async def get_usage_logs(skip: int = 0, limit: int = 100, user_id: Optional[int] = None, db: AsyncSession = Depends(get_db)):
    filters = {"user_id": user_id} if user_id else {}
    logs = await usage_log_crud.get_multi(session=db, skip=skip, limit=limit, filters=filters)
    total = await usage_log_crud.count(session=db, filters=filters)
    pages = (total + limit - 1) // limit
    
    return UsageLogListResponse(
        items=[UsageLogRead.from_orm(log) for log in logs],
        total=total,
        page=skip // limit + 1,
        size=limit,
        pages=pages
    )

@usage_log_router.post("/", response_model=UsageLogRead, status_code=status.HTTP_201_CREATED)
async def create_usage_log(log_data: UsageLogCreate, db: AsyncSession = Depends(get_db)):
    new_log = await usage_log_crud.create(session=db, obj_data=log_data)
    return UsageLogRead.from_orm(new_log)

# CreditCode Router
credit_code_router = APIRouter(prefix="/api/v1/credit-codes", tags=["credit-codes"])

@credit_code_router.get("/", response_model=CreditCodeListResponse)
async def get_credit_codes(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    codes = await credit_code_crud.get_multi(session=db, skip=skip, limit=limit)
    total = await credit_code_crud.count(session=db)
    pages = (total + limit - 1) // limit
    
    return CreditCodeListResponse(
        items=[CreditCodeRead.from_orm(code) for code in codes],
        total=total,
        page=skip // limit + 1,
        size=limit,
        pages=pages
    )

@credit_code_router.get("/{code_id}", response_model=CreditCodeRead)
async def get_credit_code(code_id: int, db: AsyncSession = Depends(get_db)):
    code = await credit_code_crud.get(session=db, id=code_id)
    if not code:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="كود الشحن غير موجود")
    return CreditCodeRead.from_orm(code)

@credit_code_router.post("/", response_model=CreditCodeRead, status_code=status.HTTP_201_CREATED)
async def create_credit_code(code_data: CreditCodeCreate, db: AsyncSession = Depends(get_db)):
    new_code = await credit_code_crud.create(session=db, obj_data=code_data)
    return CreditCodeRead.from_orm(new_code)

@credit_code_router.put("/{code_id}", response_model=CreditCodeRead)
async def update_credit_code(code_id: int, code_update: CreditCodeUpdate, db: AsyncSession = Depends(get_db)):
    code = await credit_code_crud.get(session=db, id=code_id)
    if not code:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="كود الشحن غير موجود")
    updated_code = await credit_code_crud.update(session=db, id=code_id, obj_data=code_update)
    return CreditCodeRead.from_orm(updated_code)

@credit_code_router.delete("/{code_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_credit_code(code_id: int, db: AsyncSession = Depends(get_db)):
    success = await credit_code_crud.delete(session=db, id=code_id)
    if not success:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="كود الشحن غير موجود")
    return None

# PaymentMethod Router
payment_method_router = APIRouter(prefix="/api/v1/payment-methods", tags=["payment-methods"])

@payment_method_router.get("/", response_model=PaymentMethodListResponse)
async def get_payment_methods(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    methods = await payment_method_crud.get_multi(session=db, skip=skip, limit=limit)
    total = await payment_method_crud.count(session=db)
    pages = (total + limit - 1) // limit
    
    return PaymentMethodListResponse(
        items=[PaymentMethodRead.from_orm(method) for method in methods],
        total=total,
        page=skip // limit + 1,
        size=limit,
        pages=pages
    )

@payment_method_router.get("/{method_id}", response_model=PaymentMethodRead)
async def get_payment_method(method_id: int, db: AsyncSession = Depends(get_db)):
    method = await payment_method_crud.get(session=db, id=method_id)
    if not method:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="طريقة الدفع غير موجودة")
    return PaymentMethodRead.from_orm(method)

@payment_method_router.post("/", response_model=PaymentMethodRead, status_code=status.HTTP_201_CREATED)
async def create_payment_method(method_data: PaymentMethodCreate, db: AsyncSession = Depends(get_db)):
    new_method = await payment_method_crud.create(session=db, obj_data=method_data)
    return PaymentMethodRead.from_orm(new_method)

@payment_method_router.put("/{method_id}", response_model=PaymentMethodRead)
async def update_payment_method(method_id: int, method_update: PaymentMethodUpdate, db: AsyncSession = Depends(get_db)):
    method = await payment_method_crud.get(session=db, id=method_id)
    if not method:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="طريقة الدفع غير موجودة")
    updated_method = await payment_method_crud.update(session=db, id=method_id, obj_data=method_update)
    return PaymentMethodRead.from_orm(updated_method)

@payment_method_router.delete("/{method_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_payment_method(method_id: int, db: AsyncSession = Depends(get_db)):
    success = await payment_method_crud.delete(session=db, id=method_id)
    if not success:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="طريقة الدفع غير موجودة")
    return None

# Subscription Router
subscription_router = APIRouter(prefix="/api/v1/subscriptions", tags=["subscriptions"])

@subscription_router.get("/", response_model=SubscriptionListResponse)
async def get_subscriptions(skip: int = 0, limit: int = 100, user_id: Optional[int] = None, db: AsyncSession = Depends(get_db)):
    filters = {"user_id": user_id} if user_id else {}
    subscriptions = await subscription_crud.get_multi(session=db, skip=skip, limit=limit, filters=filters)
    total = await subscription_crud.count(session=db, filters=filters)
    pages = (total + limit - 1) // limit
    
    return SubscriptionListResponse(
        items=[SubscriptionRead.from_orm(sub) for sub in subscriptions],
        total=total,
        page=skip // limit + 1,
        size=limit,
        pages=pages
    )

@subscription_router.get("/{subscription_id}", response_model=SubscriptionRead)
async def get_subscription(subscription_id: int, db: AsyncSession = Depends(get_db)):
    subscription = await subscription_crud.get(session=db, id=subscription_id)
    if not subscription:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="الاشتراك غير موجود")
    return SubscriptionRead.from_orm(subscription)

@subscription_router.post("/", response_model=SubscriptionRead, status_code=status.HTTP_201_CREATED)
async def create_subscription(sub_data: SubscriptionCreate, db: AsyncSession = Depends(get_db)):
    new_sub = await subscription_crud.create(session=db, obj_data=sub_data)
    return SubscriptionRead.from_orm(new_sub)

@subscription_router.put("/{subscription_id}", response_model=SubscriptionRead)
async def update_subscription(subscription_id: int, sub_update: SubscriptionUpdate, db: AsyncSession = Depends(get_db)):
    subscription = await subscription_crud.get(session=db, id=subscription_id)
    if not subscription:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="الاشتراك غير موجود")
    updated_sub = await subscription_crud.update(session=db, id=subscription_id, obj_data=sub_update)
    return SubscriptionRead.from_orm(updated_sub)

@subscription_router.delete("/{subscription_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subscription(subscription_id: int, db: AsyncSession = Depends(get_db)):
    success = await subscription_crud.delete(session=db, id=subscription_id)
    if not success:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="الاشتراك غير موجود")
    return None
