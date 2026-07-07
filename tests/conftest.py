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
        mocked.CACHE_MAX_ENTRIES = 5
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
def mock_player_data_dict():
    return {
        "account": {
            "uid": "4899748638",
            "nickname": "Ƭɴɪᴛᴀᴄʜɪ",
            "level": 60,
            "region": "IND",
            "account_type": "Normal"
        },
        "rank": {
            "battle_royale": {"rank_name": "Platinum IV", "rank_code": 104, "points": 2541, "visible": True},
            "clash_squad": {"rank_name": "Gold III", "rank_code": 203, "points": 261, "visible": True}
        },
        "stats": {
            "battle_royale": {
                "solo": {"matches": 0, "wins": 0, "win_rate": "0.00%", "kills": 0, "deaths": 0, "kd_ratio": 0.0, "headshots": 0, "headshot_rate": "0.00%", "avg_damage_per_match": 0.0, "booyahs": 0},
                "duo": {"matches": 0, "wins": 0, "win_rate": "0.00%", "kills": 0, "deaths": 0, "kd_ratio": 0.0, "headshots": 0, "headshot_rate": "0.00%", "avg_damage_per_match": 0.0, "booyahs": 0},
                "squad": {"matches": 0, "wins": 0, "win_rate": "0.00%", "kills": 0, "deaths": 0, "kd_ratio": 0.0, "headshots": 0, "headshot_rate": "0.00%", "avg_damage_per_match": 0.0, "booyahs": 0}
            },
            "clash_squad": {
                "ranked": {"matches": 0, "wins": 0, "win_rate": "0.00%", "kills": 0, "kd_ratio": 0.0}
            }
        },
        "social": {"guild": None},
        "pet": None,
        "cosmetics": {"avatar_id": 0, "banner_id": 0, "equipped_outfit_ids": [], "equipped_weapon_skin_ids": []},
        "pass": {"booyah_pass_level": 0, "fire_pass_status": "Basic", "fire_pass_badge_count": 0},
        "credit": {"score": 100, "reward_claimed": False},
        "ban": {"is_banned": False}
    }
