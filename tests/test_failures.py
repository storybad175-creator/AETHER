import pytest
import asyncio
from api.errors import FFError, ErrorCode
from core.decoder import decode_player_data
from core.crypto import aes_encrypt
from core.transport import transport
from unittest.mock import patch, AsyncMock, MagicMock

def test_fm04_key_rotation():
    # FM-04: AES KEY ROTATION
    # Decryption succeeds but protobuf parse fails
    with pytest.raises(FFError) as excinfo:
        with patch("core.decoder.decode_response", side_effect=Exception("tag out of range")):
             decode_player_data(aes_encrypt(b"data"))

    assert excinfo.value.code == ErrorCode.DECODE_ERROR
    assert excinfo.value.extra.get("possible_key_rotation") is True

@pytest.mark.asyncio
async def test_fm06_network_timeout():
    # FM-06: NETWORK TIMEOUT
    mock_session = MagicMock()
    mock_post = MagicMock()
    mock_post.__aenter__.side_effect = asyncio.TimeoutError()
    mock_session.post.return_value = mock_post
    mock_session.closed = False

    with patch("core.transport.transport._session", mock_session):
        with pytest.raises(FFError) as excinfo:
            # Force attempt failure
            await transport.post("http://test.com", b"data", retry_count=1)

        assert excinfo.value.code == ErrorCode.TIMEOUT

def test_fm10_missing_optional_fields():
    # FM-10: MISSING OPTIONAL PROTO FIELDS
    # Full decoder should not crash on empty payload because of defaults in Pydantic models
    with patch("core.decoder.aes_decrypt", return_value=b""):
        with patch("core.decoder.decode_response", return_value={"account": {"uid": "123"}}):
            res = decode_player_data(b"fake_encrypted")
            assert res.account.nickname is None
            assert res.rank.battle_royale.rank_name == "Unknown"
