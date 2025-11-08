from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, DECIMAL, JSON, BigInteger, ForeignKey, text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database.database import Base
from sqlalchemy.dialects.postgresql import JSONB
from pgvector.sqlalchemy import Vector


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    balance = Column(BigInteger, default=100000, nullable=False)  # Balance in units
    is_active = Column(Boolean, default=True, nullable=False)
    memory_profile = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="user", cascade="all, delete-orphan")
    files = relationship("File", back_populates="user", cascade="all, delete-orphan")
    usage_logs = relationship("UsageLog", back_populates="user", cascade="all, delete-orphan")
    active_sessions = relationship("ActiveSession", back_populates="user", cascade="all, delete-orphan")


class ActiveSession(Base):
    __tablename__ = "active_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    session_token = Column(String(255), unique=True, nullable=False, index=True)
    refresh_token = Column(String(255), unique=True, nullable=False, index=True)
    device_info = Column(JSON, default={})
    ip_address = Column(String(45))  # Support IPv6
    user_agent = Column(Text)
    is_active = Column(Boolean, default=True, nullable=False)
    last_activity = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="active_sessions")


class LLMModel(Base):
    __tablename__ = "llm_models"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    provider = Column(String(100), nullable=False)
    api_endpoint = Column(Text)
    api_standard = Column(String(50), nullable=False)
    api_key_name = Column(String(100), nullable=True)
    price_per_million_input_tokens = Column(DECIMAL(10, 6), nullable=False)
    price_per_million_output_tokens = Column(DECIMAL(10, 6), nullable=False)
    role = Column(String(50), nullable=True, unique=True)
    parameters = Column(JSONB) # حقل للمحددات (temperature, max_tokens)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Tool(Base):
    __tablename__ = "tools"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=False)
    function_name = Column(String(255), nullable=False)
    price_usd = Column(DECIMAL(10, 6), default=0.0)
    api_key_name = Column(String(100))
    is_active = Column(Boolean, default=True, nullable=False)
    parameters = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Conversation(Base):
    __tablename__ = "conversations"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), default="New Conversation")
    summary = Column(Text)
    total_messages = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    usage_logs = relationship("UsageLog", back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    tokens_used = Column(Integer, default=0)
    cost_usd = Column(DECIMAL(10, 6), default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    conversation = relationship("Conversation", back_populates="messages")
    user = relationship("User", back_populates="messages")


class File(Base):
    __tablename__ = "files"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(Text, nullable=False)
    file_size = Column(Integer)
    mime_type = Column(String(100))
    file_type = Column(String(50))
    processing_status = Column(String(50), default="pending")
    vector_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="files")
    chunks = relationship("FileChunk", back_populates="file", cascade="all, delete-orphan")


class FileChunk(Base):
    __tablename__ = "file_chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    file_id = Column(Integer, ForeignKey("files.id", ondelete="CASCADE"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    # Using SQLAlchemy's TypeDecorator for pgvector
    embedding = Column(Vector(1536))  # Will be handled as vector in SQLAlchemy
    meta_data= Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    file = relationship("File", back_populates="chunks")


class UsageLog(Base):
    __tablename__ = "usage_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    action_type = Column(String(50), nullable=False)
    model_name = Column(String(255))
    tool_name = Column(String(255))
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    cost_usd = Column(DECIMAL(10, 6), default=0.0)
    duration_ms = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="usage_logs")
    conversation = relationship("Conversation", back_populates="usage_logs")

class CreditCode(Base):
    """جدول أكواد الشحن"""
    __tablename__ = "credit_codes"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    credit_amount = Column(Integer, nullable=False)  # Amount in units
    discount_percentage = Column(DECIMAL(5, 2), default=0.0)  # Discount if applicable
    max_uses = Column(Integer, default=1)  # Maximum number of uses
    current_uses = Column(Integer, default=0)  # Current usage count
    is_active = Column(Boolean, default=True, nullable=False)
    expires_at = Column(DateTime(timezone=True))
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    creator = relationship("User", foreign_keys=[created_by])
    transactions = relationship("CreditTransaction", back_populates="credit_code", cascade="all, delete-orphan")


class CreditTransaction(Base):
    """جدول معاملات شحن الرصيد"""
    __tablename__ = "credit_transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    credit_code_id = Column(Integer, ForeignKey("credit_codes.id", ondelete="CASCADE"), nullable=True)
    transaction_type = Column(String(50), nullable=False)  # 'purchase', 'gift', 'refund', 'deduction'
    amount = Column(Integer, nullable=False)  # Amount in units
    amount_usd = Column(DECIMAL(10, 2), default=0.0)  # Amount in USD
    payment_method = Column(String(50))  # 'credit_code', 'stripe', 'plisio', 'admin'
    payment_id = Column(String(255))  # External payment ID
    status = Column(String(50), default="pending")  # 'pending', 'completed', 'failed', 'refunded'
    meta_data= Column(JSON, default={})  # Additional transaction data
    processed_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id])
    credit_code = relationship("CreditCode", back_populates="transactions")
    processor = relationship("User", foreign_keys=[processed_by])
    payment_records = relationship("PaymentRecord", back_populates="credit_transaction", cascade="all, delete-orphan")


class PaymentMethod(Base):
    """جدول طرق الدفع"""
    __tablename__ = "payment_methods"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    provider = Column(String(100), nullable=False)  # 'stripe', 'plisio'
    is_active = Column(Boolean, default=True, nullable=False)
    min_amount_usd = Column(DECIMAL(10, 2), default=1.0)
    max_amount_usd = Column(DECIMAL(10, 2), default=1000.0)
    supported_currencies = Column(JSON, default=["USD"])  # Supported currencies
    fees_percentage = Column(DECIMAL(5, 2), default=0.0)  # Provider fees
    fixed_fee_usd = Column(DECIMAL(10, 2), default=0.0)  # Fixed fee
    meta_data= Column(JSON, default={})  # Provider configuration
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    payment_records = relationship("PaymentRecord", back_populates="payment_method")


class PaymentRecord(Base):
    """جدول سجل الدفعات"""
    __tablename__ = "payment_records"
    
    id = Column(Integer, primary_key=True, index=True)
    credit_transaction_id = Column(Integer, ForeignKey("credit_transactions.id", ondelete="CASCADE"), nullable=False)
    payment_method_id = Column(Integer, ForeignKey("payment_methods.id", ondelete="CASCADE"), nullable=False)
    external_payment_id = Column(String(255), nullable=True)  # Payment provider ID
    payment_intent_id = Column(String(255))  # Stripe PaymentIntent ID
    session_id = Column(String(255))  # Plisio session ID
    amount_usd = Column(DECIMAL(10, 2), nullable=False)
    currency = Column(String(10), default="USD")
    status = Column(String(50), default="pending")  # 'pending', 'processing', 'succeeded', 'failed', 'cancelled'
    gateway_response = Column(JSON, default={})  # Provider response data
    webhook_data = Column(JSON, default={})  # Webhook notification data
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    completed_at = Column(DateTime(timezone=True))
    
    # Relationships
    credit_transaction = relationship("CreditTransaction", back_populates="payment_records")
    payment_method = relationship("PaymentMethod", back_populates="payment_records")


class Subscription(Base):
    """جدول الاشتراكات الشهرية"""
    __tablename__ = "subscriptions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    plan_name = Column(String(100), nullable=False)
    monthly_credits = Column(Integer, nullable=False)
    monthly_price_usd = Column(DECIMAL(10, 2), nullable=False)
    payment_method_id = Column(Integer, ForeignKey("payment_methods.id", ondelete="SET NULL"))
    status = Column(String(50), default="active")  # 'active', 'cancelled', 'expired'
    starts_at = Column(DateTime(timezone=True), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    next_billing_date = Column(DateTime(timezone=True))
    auto_renewal = Column(Boolean, default=True)
    meta_data= Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")
    payment_method = relationship("PaymentMethod")


# Import models to register them with Base

# Import models to register them with Base
__all__ = [
    "User",
    "ActiveSession",
    "LLMModel", 
    "Tool",
    "Conversation",
    "Message",
    "File",
    "FileChunk",
    "UsageLog",
    "CreditCode",
    "CreditTransaction", 
    "PaymentMethod",
    "PaymentRecord",
    "Subscription"

]