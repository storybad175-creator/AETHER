import pytest
import asyncio
import time
from unittest.mock import MagicMock, AsyncMock, patch
from config.settings import settings
from api.schemas import PlayerData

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
def mock_player_data(mock_player_data_dict):
    return PlayerData(**mock_player_data_dict)

@pytest.fixture
def mock_player_data_dict():
    return {
        "account": {
            "uid": "4899748638",
            "nickname": "Ƭɴɪᴛᴀᴄʜɪ",
            "level": 60,
            "region": "IND",
            "created_at_epoch": 1641513600,
            "last_login_epoch": 1735862400
        },
        "rank": {
            "battle_royale": {"rank_name": "Platinum IV", "rank_code": 104, "points": 2541},
            "clash_squad": {"rank_name": "Gold III", "rank_code": 203, "points": 261}
        },
        "stats": {
            "battle_royale": {
                "solo": {"matches": 10, "wins": 2, "kills": 50},
                "duo": {"matches": 5, "wins": 1, "kills": 20},
                "squad": {"matches": 20, "wins": 5, "kills": 100}
            },
            "clash_squad": {
                "ranked": {"matches": 30, "wins": 15, "kills": 80}
            }
        },
        "social": {"guild": None},
        "cosmetics": {"equipped_outfit_ids": [1, 2], "equipped_weapon_skin_ids": [3]},
        "pass": {"booyah_pass_level": 50},
        "credit": {"score": 100},
        "ban": {"is_banned": False}
    }
