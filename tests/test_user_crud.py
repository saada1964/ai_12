import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
import uuid
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text
from fastapi.testclient import TestClient
import pytest_asyncio

# Import the application and dependencies
from main import app
from database.database import get_db, AsyncSessionLocal
from crud.schemas.user import UserCreate, UserUpdate
from crud.operations import user_crud
from utils.helpers import ValidationHelper, SecurityHelper
from utils.errors import ValidationError, NotFoundError
from models.models import User

# Test database configuration
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest_asyncio.fixture(scope="session")
async def test_engine():
    """Create test database engine."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        future=True
    )
    
    # Create only the tables needed for these tests (avoid DB-specific types)
    async with engine.begin() as conn:
        # Import only User model to avoid Postgres-only types like JSONB
        # Import only the subset of models needed for these tests to avoid Postgres-only types
        from models.models import Base, User, Conversation, Message, File, ActiveSession, UsageLog
        # create only the tables required by the user-related tests
        tables_to_create = [
            User.__table__,
            Conversation.__table__,
            Message.__table__,
            File.__table__,
            ActiveSession.__table__,
            UsageLog.__table__,
        ]
        await conn.run_sync(Base.metadata.create_all, tables=tables_to_create)
    
    yield engine
    
    # Clean up
    await engine.dispose()

@pytest_asyncio.fixture
async def test_session(test_engine):
    """Create test database session using a nested transaction so each test is isolated.

    We begin a transaction on the connection and bind the session to that connection.
    After the test we rollback the transaction so the DB is unchanged for the next test.
    """
    async_session = sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )

    # Use a connection and a transaction per test, then rollback at the end
    async with test_engine.connect() as conn:
        trans = await conn.begin()
        async with async_session(bind=conn) as session:
            yield session
            # rollback any DB changes made during the test
            await session.rollback()
        # rollback outer transaction to clean up even committed changes
        await trans.rollback()

@pytest.fixture
def test_client(test_engine):
    """Create test client that overrides the DB dependency to use the test engine."""
    from database.database import get_db
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm import sessionmaker

    async_session = sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async def override_get_db():
        async with async_session() as session:
            yield session

    # Override the dependency
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client

    # Clean up override
    app.dependency_overrides.pop(get_db, None)

@pytest.fixture
def mock_user_data():
    """Mock user data for testing."""
    # Generate unique username/email per test to avoid UNIQUE constraint collisions
    unique_suffix = uuid.uuid4().hex[:8]
    return {
        "username": f"testuser_{unique_suffix}",
        "email": f"test_{unique_suffix}@example.com",
        "hashed_password": "hashedpassword123",
        "balance": 100000,
        "is_active": True,
        "memory_profile": {"preferences": {"language": "ar"}}
    }

class TestUserCRUD:
    """Test User CRUD operations"""
    
    @pytest.mark.asyncio
    async def test_create_user(self, test_session, mock_user_data):
        """Test creating a new user"""
        user_data = UserCreate(**mock_user_data)
        
        user = await user_crud.create(session=test_session, obj_data=user_data)
        
        assert user.id is not None
        assert user.username == mock_user_data["username"]
        assert user.email == mock_user_data["email"]
        assert user.balance == mock_user_data["balance"]
        assert user.is_active == mock_user_data["is_active"]
    
    @pytest.mark.asyncio
    async def test_get_user_by_id(self, test_session, mock_user_data):
        """Test getting user by ID"""
        # First create a user
        user_data = UserCreate(**mock_user_data)
        created_user = await user_crud.create(session=test_session, obj_data=user_data)
        
        # Then retrieve it
        retrieved_user = await user_crud.get(session=test_session, id=created_user.id)
        
        assert retrieved_user is not None
        assert retrieved_user.id == created_user.id
        assert retrieved_user.username == created_user.username
    
    @pytest.mark.asyncio
    async def test_get_user_by_email(self, test_session, mock_user_data):
        """Test getting user by email"""
        # Create user
        user_data = UserCreate(**mock_user_data)
        await user_crud.create(session=test_session, obj_data=user_data)
        
        # Retrieve by email
        user = await user_crud.get_by_email(session=test_session, email=mock_user_data["email"])
        
        assert user is not None
        assert user.email == mock_user_data["email"]
    
    @pytest.mark.asyncio
    async def test_get_user_by_username(self, test_session, mock_user_data):
        """Test getting user by username"""
        # Create user
        user_data = UserCreate(**mock_user_data)
        await user_crud.create(session=test_session, obj_data=user_data)
        
        # Retrieve by username
        user = await user_crud.get_by_username(session=test_session, username=mock_user_data["username"])
        
        assert user is not None
        assert user.username == mock_user_data["username"]
    
    @pytest.mark.asyncio
    async def test_update_user(self, test_session, mock_user_data):
        """Test updating user"""
        # Create user
        user_data = UserCreate(**mock_user_data)
        created_user = await user_crud.create(session=test_session, obj_data=user_data)
        
        # Update user
        update_data = UserUpdate(balance=150000, is_active=False)
        updated_user = await user_crud.update(session=test_session, id=created_user.id, obj_data=update_data)
        
        assert updated_user.balance == 150000
        assert updated_user.is_active == False
    
    @pytest.mark.asyncio
    async def test_delete_user(self, test_session, mock_user_data):
        """Test deleting user"""
        # Create user
        user_data = UserCreate(**mock_user_data)
        created_user = await user_crud.create(session=test_session, obj_data=user_data)
        
        # Delete user
        success = await user_crud.delete(session=test_session, id=created_user.id)
        assert success is True
        
        # Verify user is deleted
        deleted_user = await user_crud.get(session=test_session, id=created_user.id)
        assert deleted_user is None
    
    @pytest.mark.asyncio
    async def test_get_user_stats(self, test_session, mock_user_data):
        """Test getting user statistics"""
        # Create user
        user_data = UserCreate(**mock_user_data)
        created_user = await user_crud.create(session=test_session, obj_data=user_data)
        
        # Get stats
        stats = await user_crud.get_user_stats(session=test_session, user_id=created_user.id)
        
        assert "total_conversations" in stats
        assert "total_messages" in stats
        assert "total_files" in stats
        assert "active_sessions" in stats
    
    @pytest.mark.asyncio
    async def test_increment_balance(self, test_session, mock_user_data):
        """Test incrementing user balance"""
        # Create user
        user_data = UserCreate(**mock_user_data)
        created_user = await user_crud.create(session=test_session, obj_data=user_data)
        initial_balance = created_user.balance
        
        # Increment balance
        updated_user = await user_crud.increment_balance(
            session=test_session, 
            user_id=created_user.id, 
            amount=50000
        )
        
        assert updated_user.balance == initial_balance + 50000
    
    @pytest.mark.asyncio
    async def test_decrement_balance(self, test_session, mock_user_data):
        """Test decrementing user balance"""
        # Create user
        user_data = UserCreate(**mock_user_data)
        created_user = await user_crud.create(session=test_session, obj_data=user_data)
        initial_balance = created_user.balance
        
        # Decrement balance
        updated_user = await user_crud.decrement_balance(
            session=test_session, 
            user_id=created_user.id, 
            amount=10000
        )
        
        assert updated_user.balance == initial_balance - 10000

class TestUserAPI:
    """Test User API endpoints"""
    
    def test_create_user_success(self, test_client, mock_user_data):
        """Test successful user creation via API"""
        response = test_client.post("/api/v1/users/", json=mock_user_data)
        
        assert response.status_code == 201
        data = response.json()
        assert data["username"] == mock_user_data["username"]
        assert data["email"] == mock_user_data["email"]
        assert "id" in data
    
    def test_create_user_duplicate_username(self, test_client, mock_user_data):
        """Test creating user with duplicate username"""
        # Create first user
        test_client.post("/api/v1/users/", json=mock_user_data)
        
        # Try to create second user with same username
        duplicate_data = mock_user_data.copy()
        duplicate_data["email"] = "different@example.com"
        
        response = test_client.post("/api/v1/users/", json=duplicate_data)
        assert response.status_code == 400
        assert "اسم المستخدم مستخدم بالفعل" in response.json()["detail"]
    
    def test_get_user_success(self, test_client, mock_user_data):
        """Test successful user retrieval via API"""
        # Create user
        create_response = test_client.post("/api/v1/users/", json=mock_user_data)
        user_id = create_response.json()["id"]
        
        # Get user
        response = test_client.get(f"/api/v1/users/{user_id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == user_id
        assert data["username"] == mock_user_data["username"]
    
    def test_get_user_not_found(self, test_client):
        """Test getting non-existent user"""
        response = test_client.get("/api/v1/users/99999")
        assert response.status_code == 404
    
    def test_update_user_success(self, test_client, mock_user_data):
        """Test successful user update via API"""
        # Create user
        create_response = test_client.post("/api/v1/users/", json=mock_user_data)
        user_id = create_response.json()["id"]
        
        # Update user
        update_data = {"balance": 200000, "is_active": False}
        response = test_client.put(f"/api/v1/users/{user_id}", json=update_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["balance"] == 200000
        assert data["is_active"] is False
    
    def test_delete_user_success(self, test_client, mock_user_data):
        """Test successful user deletion via API"""
        # Create user
        create_response = test_client.post("/api/v1/users/", json=mock_user_data)
        user_id = create_response.json()["id"]
        
        # Delete user
        response = test_client.delete(f"/api/v1/users/{user_id}")
        assert response.status_code == 204
    
    def test_list_users_pagination(self, test_client, mock_user_data):
        """Test user listing with pagination"""
        # Create multiple users
        for i in range(5):
            user_data = mock_user_data.copy()
            user_data["username"] = f"user{i}"
            user_data["email"] = f"user{i}@example.com"
            test_client.post("/api/v1/users/", json=user_data)
        
        # Get list with pagination
        response = test_client.get("/api/v1/users/?skip=0&limit=3")
        
        assert response.status_code == 200
        data = response.json()
        # There may be pre-existing users in the test DB from previous tests,
        # so assert we have at least the 5 users we just created and pagination
        # returned the requested page size.
        assert data["total"] >= 5
        assert len(data["items"]) == 3
        assert data["page"] == 1
        assert data["size"] == 3
        # pages should reflect the total count with the given page size
        import math
        expected_pages = math.ceil(data["total"] / data["size"]) if data["size"] else 0
        assert data["pages"] == expected_pages

class TestValidationHelpers:
    """Test validation helper functions"""
    
    def test_valid_email(self):
        """Test email validation"""
        valid_emails = [
            "user@example.com",
            "test.user@domain.co.uk",
            "admin+tag@example.org"
        ]
        
        for email in valid_emails:
            assert ValidationHelper.is_valid_email(email) is True
    
    def test_invalid_email(self):
        """Test invalid email validation"""
        invalid_emails = [
            "invalid-email",
            "@domain.com",
            "user@",
            "user..user@example.com"
        ]
        
        for email in invalid_emails:
            assert ValidationHelper.is_valid_email(email) is False
    
    def test_valid_username(self):
        """Test username validation"""
        valid_usernames = [
            "user123",
            "test_user",
            "user-name",
            "UserName123"
        ]
        
        for username in valid_usernames:
            assert ValidationHelper.is_valid_username(username) is True
    
    def test_invalid_username(self):
        """Test invalid username validation"""
        invalid_usernames = [
            "ab",  # too short
            "",  # empty
            "user@name",  # invalid characters
            " " * 60  # too long
        ]
        
        for username in invalid_usernames:
            assert ValidationHelper.is_valid_username(username) is False
    
    def test_strong_password(self):
        """Test password strength validation"""
        strong_password = "StrongPass123!"
        weak_password = "123"
        
        strong_result = ValidationHelper.is_strong_password(strong_password)
        weak_result = ValidationHelper.is_strong_password(weak_password)
        
        assert strong_result["is_strong"] is True
        assert weak_result["is_strong"] is False
    
    def test_sanitize_filename(self):
        """Test filename sanitization"""
        unsafe_filename = "file<name>with|special*chars?.txt"
        sanitized = ValidationHelper.sanitize_filename(unsafe_filename)
        
        assert "<" not in sanitized
        assert ">" not in sanitized
        assert "|" not in sanitized
        assert "*" not in sanitized
        assert "?" not in sanitized

class TestSecurityHelpers:
    """Test security helper functions"""
    
    def test_generate_api_key(self):
        """Test API key generation"""
        api_key = SecurityHelper.generate_api_key()
        
        assert api_key.startswith("sk-")
        assert len(api_key) > 10
    
    def test_generate_session_id(self):
        """Test session ID generation"""
        session_id = SecurityHelper.generate_session_id()
        
        assert len(session_id) == 36  # UUID length
        assert "-" in session_id  # UUID format
    
    def test_hash_password(self):
        """Test password hashing"""
        password = "testpassword123"
        password_hash, salt = SecurityHelper.hash_password(password)
        
        assert len(password_hash) == 64  # SHA256 hex length
        assert len(salt) == 32  # salt hex length
        
        # Verify same password produces same hash
        password_hash2, salt2 = SecurityHelper.hash_password(password, salt)
        assert password_hash == password_hash2
    
    def test_verify_password(self):
        """Test password verification"""
        password = "testpassword123"
        password_hash, salt = SecurityHelper.hash_password(password)
        
        # Correct password
        assert SecurityHelper.verify_password(password, password_hash, salt) is True
        
        # Wrong password
        assert SecurityHelper.verify_password("wrongpassword", password_hash, salt) is False

class TestHealthChecks:
    """Test health check endpoints"""
    
    def test_health_check(self, test_client):
        """Test main health check endpoint"""
        response = test_client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "environment" in data
    
    def test_root_endpoint(self, test_client):
        """Test root endpoint"""
        response = test_client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "docs" in data

# Pytest configuration
pytest_plugins = ("pytest_asyncio",)

# Run tests with: pytest -v
if __name__ == "__main__":
    pytest.main([__file__])
