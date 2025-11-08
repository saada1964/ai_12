# UsageLog CRUD
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from models.models import UsageLog
from crud.schemas.usage_log import UsageLogCreate, UsageLogUpdate
from crud.operations.base_crud import BaseCRUD
from core.logger import get_logger

logger = get_logger("UsageLogCRUD")

class UsageLogCRUD(BaseCRUD[UsageLog, UsageLogCreate, UsageLogUpdate]):
    """CRUD operations لـ UsageLog"""
    
    def __init__(self):
        super().__init__(UsageLog)
    
    async def get_by_user(self, session: AsyncSession, user_id: int) -> List[UsageLog]:
        """الحصول على سجلات استخدام المستخدم"""
        try:
            result = await session.execute(
                select(UsageLog).where(UsageLog.user_id == user_id).order_by(UsageLog.created_at.desc())
            )
            return result.scalars().all()
        except Exception as e:
            logger.error(f"خطأ في الحصول على سجلات المستخدم {user_id}: {e}")
            raise

usage_log_crud = UsageLogCRUD()

# CreditCode CRUD
from models.models import CreditCode
from crud.schemas.credit_code import CreditCodeCreate, CreditCodeUpdate

class CreditCodeCRUD(BaseCRUD[CreditCode, CreditCodeCreate, CreditCodeUpdate]):
    """CRUD operations لـ CreditCode"""
    
    def __init__(self):
        super().__init__(CreditCode)
    
    async def get_by_code(self, session: AsyncSession, code: str) -> Optional[CreditCode]:
        """الحصول على كود الشحن"""
        try:
            result = await session.execute(select(CreditCode).where(CreditCode.code == code))
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"خطأ في الحصول على كود الشحن {code}: {e}")
            raise

credit_code_crud = CreditCodeCRUD()

# CreditTransaction CRUD
from models.models import CreditTransaction
from crud.schemas.credit_transaction import CreditTransactionCreate, CreditTransactionUpdate

class CreditTransactionCRUD(BaseCRUD[CreditTransaction, CreditTransactionCreate, CreditTransactionUpdate]):
    """CRUD operations لـ CreditTransaction"""
    
    def __init__(self):
        super().__init__(CreditTransaction)

credit_transaction_crud = CreditTransactionCRUD()

# PaymentMethod CRUD
from models.models import PaymentMethod
from crud.schemas.payment_method import PaymentMethodCreate, PaymentMethodUpdate

class PaymentMethodCRUD(BaseCRUD[PaymentMethod, PaymentMethodCreate, PaymentMethodUpdate]):
    """CRUD operations لـ PaymentMethod"""
    
    def __init__(self):
        super().__init__(PaymentMethod)

payment_method_crud = PaymentMethodCRUD()

# PaymentRecord CRUD
from models.models import PaymentRecord
from crud.schemas.payment_record import PaymentRecordCreate, PaymentRecordUpdate

class PaymentRecordCRUD(BaseCRUD[PaymentRecord, PaymentRecordCreate, PaymentRecordUpdate]):
    """CRUD operations لـ PaymentRecord"""
    
    def __init__(self):
        super().__init__(PaymentRecord)

payment_record_crud = PaymentRecordCRUD()

# Subscription CRUD
from models.models import Subscription
from crud.schemas.subscription import SubscriptionCreate, SubscriptionUpdate

class SubscriptionCRUD(BaseCRUD[Subscription, SubscriptionCreate, SubscriptionUpdate]):
    """CRUD operations لـ Subscription"""
    
    def __init__(self):
        super().__init__(Subscription)

subscription_crud = SubscriptionCRUD()
