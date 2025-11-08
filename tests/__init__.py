# Tests Package
# اختبارات شاملة للمشروع

# يمكن إضافة إعدادات pytest هنا
import pytest

# Fixtures المشتركة
@pytest.fixture
def sample_user_data():
    """بيانات مستخدم عينة للاختبارات"""
    return {
        "username": "testuser",
        "email": "test@example.com",
        "hashed_password": "hashedpassword123",
        "balance": 100000,
        "is_active": True,
        "memory_profile": {"preferences": {"language": "ar"}}
    }

# إعدادات pytest
def pytest_configure(config):
    """تكوين pytest"""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "unit: marks tests as unit tests"
    )
