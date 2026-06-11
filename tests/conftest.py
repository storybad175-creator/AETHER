import pytest
import asyncio
import time
from unittest.mock import MagicMock, AsyncMock, patch
from config.settings import settings

@pytest.fixture
def mock_settings():
    with patch("config.settings.settings") as mocked:
        mocked.AES_KEY = "0" * 64
        mocked.AES_IV = "0" * 32
        mocked.GARENA_GUEST_UID = "test_uid"
        mocked.GARENA_GUEST_TOKEN = "test_token"
        mocked.OB_VERSION = "OB53"
        mocked.CACHE_TTL_SECONDS = 300
        mocked.CACHE_MAX_ENTRIES = 500
        mocked.RATE_LIMIT_RPM = 30
        yield mocked

@pytest.fixture
def sample_uid():
    return "4899748638"

@pytest.fixture
def sample_region():
    return "IND"

@pytest.fixture
def mock_jwt():
    return "mock.jwt.token"

@pytest.fixture
def mock_player_response_bytes():
    # This should be valid AES encrypted protobuf but we mock the decoder/crypto usually
    return b"encrypted_bytes"
