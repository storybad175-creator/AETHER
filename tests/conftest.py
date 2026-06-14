import pytest
import asyncio
import time
from unittest.mock import MagicMock, AsyncMock, patch
from core.proto import encode_varint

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
def mock_encrypted_response():
    # Construct a valid-ish encrypted protobuf response for a full player
    # 1: Account, 2: Rank, 3: Stats, etc.
    # We use Strategy B logic to build it

    def pack(field_id: int, val: bytes) -> bytes:
        tag = (field_id << 3) | 2
        return encode_varint(tag) + encode_varint(len(val)) + val

    # Account (1) -> Nickname (102)
    acc = pack(102, b"Jules") + pack(101, b"4899748638")
    # Rank (2) -> BR Rank (201)
    rank = b"\xc8\x0c" + encode_varint(601) # Tag 201 wire 0
    # Stats (3) -> BR Solo (301) -> Matches (401)
    solo = b"\x88\x19" + encode_varint(100)
    stats = pack(301, solo)

    full_proto = pack(1, acc) + pack(2, rank) + pack(3, stats)

    from core.crypto import aes_encrypt
    return aes_encrypt(full_proto)
