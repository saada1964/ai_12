from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from models.models import LLMModel
from crud.schemas.llm_model import LLMModelCreate, LLMModelUpdate, LLMModelRead
from crud.operations.base_crud import BaseCRUD
from core.logger import get_logger
from decimal import Decimal

logger = get_logger("LLMModelCRUD")


async def _refresh_cache_safe() -> None:
    """Helper to refresh the model cache while avoiding circular imports and
    centralizing error handling.
    """
    try:
        from core.model_cache import refresh_model_cache
        await refresh_model_cache()
    except Exception:
        logger.exception("خطأ أثناء تحديث كاش النماذج")

class LLMModelCRUD(BaseCRUD[LLMModel, LLMModelCreate, LLMModelUpdate]):
    """CRUD operations لـ LLMModel"""
    
    def __init__(self):
        super().__init__(LLMModel)
    
    async def get_by_name(self, session: AsyncSession, name: str) -> Optional[LLMModel]:
        """الحصول على نموذج بالاسم"""
        try:
            result = await session.execute(select(LLMModel).where(LLMModel.name == name))
            model = result.scalar_one_or_none()
            
            if model:
                logger.info(f"تم العثور على النموذج بالاسم: {name}")
            else:
                logger.warning(f"لم يتم العثور على النموذج بالاسم: {name}")
            
            return model
            
        except Exception as e:
            logger.error(f"خطأ في الحصول على النموذج بالاسم {name}: {e}")
            raise
    
    async def get_active_models(self, session: AsyncSession) -> List[LLMModel]:
        """الحصول على النماذج النشطة"""
        try:
            result = await session.execute(
                select(LLMModel)
                .where(LLMModel.is_active == True)
                .order_by(LLMModel.role, LLMModel.name)
            )
            models = result.scalars().all()
            
            logger.info(f"تم الحصول على {len(models)} نموذج نشط")
            return models
            
        except Exception as e:
            logger.error(f"خطأ في الحصول على النماذج النشطة: {e}")
            raise
    
    async def get_by_provider(self, session: AsyncSession, provider: str) -> List[LLMModel]:
        """الحصول على النماذج بمقدم خدمة"""
        try:
            result = await session.execute(
                select(LLMModel)
                .where(and_(LLMModel.provider == provider, LLMModel.is_active == True))
                .order_by(LLMModel.name)
            )
            models = result.scalars().all()
            
            logger.info(f"تم الحصول على {len(models)} نموذج من {provider}")
            return models
            
        except Exception as e:
            logger.error(f"خطأ في الحصول على النماذج من {provider}: {e}")
            raise
    
    async def get_by_role(self, session: AsyncSession, role: str) -> List[LLMModel]:
        """الحصول على النماذج بدور محدد"""
        try:
            result = await session.execute(
                select(LLMModel)
                .where(and_(LLMModel.role == role, LLMModel.is_active == True))
                .order_by(LLMModel.name)
            )
            models = result.scalars().all()
            
            logger.info(f"تم الحصول على {len(models)} نموذج بدور {role}")
            return models
            
        except Exception as e:
            logger.error(f"خطأ في الحصول على النماذج بدور {role}: {e}")
            raise
    
    async def calculate_cost(
        self,
        session: AsyncSession,
        model_id: int,
        input_tokens: int,
        output_tokens: int
    ) -> Decimal:
        """حساب تكلفة استخدام النموذج"""
        try:
            model = await self.get(session, model_id)
            if not model:
                logger.warning(f"النموذج {model_id} غير موجود")
                return Decimal('0.0')
            
            input_cost = (Decimal(input_tokens) / 1_000_000) * model.price_per_million_input_tokens
            output_cost = (Decimal(output_tokens) / 1_000_000) * model.price_per_million_output_tokens
            total_cost = input_cost + output_cost
            
            logger.info(f"تكلفة النموذج {model.name}: {total_cost} دولار")
            return total_cost
            
        except Exception as e:
            logger.error(f"خطأ في حساب تكلفة النموذج {model_id}: {e}")
            raise
    
    async def get_cheapest_model(
        self,
        session: AsyncSession,
        role: Optional[str] = None
    ) -> Optional[LLMModel]:
        """الحصول على أرخص نموذج"""
        try:
            query = select(LLMModel).where(LLMModel.is_active == True)
            
            if role:
                query = query.where(LLMModel.role == role)
            
            # ترتيب حسب متوسط السعر
            query = query.order_by(
                (LLMModel.price_per_million_input_tokens + LLMModel.price_per_million_output_tokens) / 2
            ).limit(1)
            
            result = await session.execute(query)
            model = result.scalar_one_or_none()
            
            if model:
                logger.info(f"أرخص نموذج: {model.name}")
            else:
                logger.warning("لم يتم العثور على نماذج")
            
            return model
            
        except Exception as e:
            logger.error(f"خطأ في الحصول على أرخص نموذج: {e}")
            raise
    
    async def get_model_comparison(
        self,
        session: AsyncSession,
        model_ids: List[int]
    ) -> List[Dict[str, Any]]:
        """مقارنة عدة نماذج"""
        try:
            result = await session.execute(
                select(LLMModel).where(LLMModel.id.in_(model_ids))
            )
            models = result.scalars().all()
            
            comparison = []
            for model in models:
                comparison.append({
                    "id": model.id,
                    "name": model.name,
                    "provider": model.provider,
                    "role": model.role,
                    "input_price_per_1k": float(model.price_per_million_input_tokens / 1000),
                    "output_price_per_1k": float(model.price_per_million_output_tokens / 1000),
                    "is_active": model.is_active,
                    "created_at": model.created_at
                })
            
            logger.info(f"تم مقارنة {len(models)} نماذج")
            return comparison
        except Exception as e:
            logger.error(f"خطأ في مقارنة النماذج: {e}")
            raise

    # ----------------------- overrides to keep cache in sync -----------------------
    async def create(self, session: AsyncSession, obj_data: LLMModelCreate) -> LLMModel:
        created = await super().create(session=session, obj_data=obj_data)

        # refresh cache after successful create
        await _refresh_cache_safe()

        return created

    async def update(self, session: AsyncSession, id: int, obj_data: LLMModelUpdate) -> Optional[LLMModel]:
        updated = await super().update(session=session, id=id, obj_data=obj_data)
        if updated:
            await _refresh_cache_safe()
        return updated

    async def delete(self, session: AsyncSession, id: int) -> bool:
        success = await super().delete(session=session, id=id)
        if success:
            await _refresh_cache_safe()
        return success

    async def bulk_create(self, session: AsyncSession, obj_data_list: List[LLMModelCreate]) -> List[LLMModel]:
        created = await super().bulk_create(session=session, obj_data_list=obj_data_list)
        await _refresh_cache_safe()
        return created

    async def bulk_delete(self, session: AsyncSession, ids: List[int]) -> int:
        deleted_count = await super().bulk_delete(session=session, ids=ids)
        await _refresh_cache_safe()
        return deleted_count
            
    
    async def update_pricing(
        self,
        session: AsyncSession,
        model_id: int,
        input_price: Optional[Decimal] = None,
        output_price: Optional[Decimal] = None
    ) -> Optional[LLMModel]:
        """تحديث أسعار النموذج"""
        try:
            model = await self.get(session, model_id)
            if not model:
                return None
            
            updates = {"updated_at": func.now()}
            if input_price is not None:
                updates["price_per_million_input_tokens"] = input_price
            if output_price is not None:
                updates["price_per_million_output_tokens"] = output_price
            
            result = await session.execute(
                select(LLMModel)
                .where(LLMModel.id == model_id)
                .values(**updates)
                .returning(LLMModel)
            )
            model = result.scalar_one_or_none()
            
            if model:
                await session.commit()
                logger.info(f"تم تحديث أسعار النموذج {model_id}")
                # Refresh cache after pricing update
                await _refresh_cache_safe()

            return model
            
        except Exception as e:
            logger.error(f"خطأ في تحديث أسعار النموذج {model_id}: {e}")
            await session.rollback()
            raise
    
    async def bulk_activate(self, session: AsyncSession, model_ids: List[int]) -> int:
        """تفعيل عدة نماذج"""
        try:
            result = await session.execute(
                LLMModel.__table__.update()
                .where(LLMModel.id.in_(model_ids))
                .values(is_active=True, updated_at=func.now())
            )
            await session.commit()
            
            activated_count = result.rowcount
            logger.info(f"تم تفعيل {activated_count} نموذج")
            # Refresh cache after bulk activation
            await _refresh_cache_safe()
            return activated_count
            
        except Exception as e:
            logger.error(f"خطأ في تفعيل النماذج: {e}")
            await session.rollback()
            raise

# تصدير instance
llm_model_crud = LLMModelCRUD()

