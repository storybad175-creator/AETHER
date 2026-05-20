import pytest
import asyncio
import time
from unittest.mock import MagicMock, AsyncMock, patch
from config.settings import settings

@pytest.fixture(autouse=True)
def mock_settings():
    from config.settings import settings as real_settings
    real_settings.AES_KEY = "0" * 64
    real_settings.AES_IV = "0" * 32
    real_settings.GARENA_GUEST_UID = "test_uid"
    real_settings.GARENA_GUEST_TOKEN = "test_token"
    real_settings.OB_VERSION = "OB53"

    # Re-initialize cipher because it's a singleton created at import time
    from core.crypto import cipher
    cipher.__init__()

    yield real_settings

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
