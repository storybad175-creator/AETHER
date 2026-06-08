import pytest
import asyncio
import time
from unittest.mock import MagicMock, AsyncMock, patch
from core.crypto import aes_encrypt
from core.proto import encode_request

@pytest.fixture
def mock_settings():
    """Mock application settings to avoid loading from .env during tests."""
    with patch("config.settings.settings") as mocked:
        # Use valid hex strings for AES keys
        mocked.AES_KEY = "0" * 64
        mocked.AES_IV = "0" * 32
        mocked.GARENA_GUEST_UID = "test_guest_uid"
        mocked.GARENA_GUEST_TOKEN = "test_guest_token"
        mocked.OB_VERSION = "OB53"
        mocked.CACHE_TTL_SECONDS = 300
        mocked.CACHE_MAX_ENTRIES = 10
        mocked.RATE_LIMIT_RPM = 30
        mocked.SERVER_PORT = 8080
        mocked.LOG_LEVEL = "INFO"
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
def mock_encrypted_response(mock_settings):
    """Creates a realistic AES-encrypted protobuf binary response for testing."""
    # We construct a nested dict that mimics Strategy B decoding results
    # and then 'reverse' it to bytes if we had a proper encoder,
    # but for testing decode_player_data, we can just mock the output of decode_response.
    # However, decode_player_data calls aes_decrypt first.

    payload = b"dummy_decrypted_protobuf_bytes"
    # To make this truly work with decode_player_data, we'd need to mock core.proto.decode_response
    # and core.crypto.aes_decrypt or provide valid encrypted bytes.
    return aes_encrypt(payload)

@pytest.fixture
def mock_player_data_dict():
    """Sample dictionary as returned by Strategy B decode_response."""
    return {
        1: { # Account
            101: b"4899748638",
            102: b"\xe1\xac\xac\xce\xb4\xce\xaa\xce\xac\xce\xb7\xce\xaa", # Nickname bytes
            103: 60,
            104: 964636,
            105: b"IND",
            113: 1641513600, # created_at
            114: 1735862400, # last_login
        },
        2: { # Rank
            201: 404, # Platinum IV
            202: 2541,
            203: 501, # Diamond I
            204: 1,
            205: 303, # Gold III
            206: 261,
            207: 1
        },
        3: { # Stats
            301: { 401: 1420, 402: 187, 403: 3801, 404: 1233, 405: 1244 }, # Solo
            302: { 401: 980, 402: 201, 403: 2710, 404: 779, 405: 880 },   # Duo
            303: { 401: 2104, 402: 540, 403: 5501, 404: 1564, 405: 1802 }, # Squad
            304: { 401: 340, 402: 198, 403: 1120 } # CS Ranked
        },
        6: { # Cosmetics
            701: 102001,
            705: [211001, 211002]
        },
        7: { # Pass
            801: 50,
            802: b"Premium"
        }
    }
