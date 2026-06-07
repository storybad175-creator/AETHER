import pytest
import asyncio
import time
from unittest.mock import MagicMock, AsyncMock, patch
from config.settings import settings as real_settings

@pytest.fixture(autouse=True)
def mock_settings():
    """
    Patches the real settings instance to ensure all modules using it
    see the mocked values during tests.
    """
    # Store original values
    original_values = {
        "AES_KEY": real_settings.AES_KEY,
        "AES_IV": real_settings.AES_IV,
        "GARENA_GUEST_UID": real_settings.GARENA_GUEST_UID,
        "GARENA_GUEST_TOKEN": real_settings.GARENA_GUEST_TOKEN,
        "OB_VERSION": real_settings.OB_VERSION,
        "RATE_LIMIT_RPM": real_settings.RATE_LIMIT_RPM,
    }

    # Set mock values
    real_settings.AES_KEY = "0" * 64
    real_settings.AES_IV = "0" * 32
    real_settings.GARENA_GUEST_UID = "test_uid"
    real_settings.GARENA_GUEST_TOKEN = "test_token"
    real_settings.OB_VERSION = "OB53"
    real_settings.RATE_LIMIT_RPM = 9999

    yield real_settings

    # Restore original values
    for key, value in original_values.items():
        setattr(real_settings, key, value)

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
def mock_player_data_dict():
    return {
        "uid": 4899748638,
        "nickname": "Ƭɴɪᴛᴀᴄʜɪ",
        "level": 60,
        "br_rank_code": 104,
        "br_points": 2541,
        "guild_id": 3037982359,
        "guild_name": "Ƭ͢ɴ_நா#கதா"
    }
