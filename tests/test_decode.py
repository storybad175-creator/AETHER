import pytest
from unittest.mock import AsyncMock, patch
from api.schemas import PlayerData
from core.decoder import decode_player_data
from api.errors import FFError, ErrorCode

@pytest.mark.asyncio
async def test_full_decode_mock(mock_settings, mock_player_data_dict):
    # Mocking the internal steps of decode_player_data to avoid real crypto/proto
    with patch("core.decoder.aes_decrypt", return_value=b"decrypted"), \
         patch("core.decoder.decode_response", return_value={1: b"acc"}), \
         patch("core.decoder.PlayerData", return_value=PlayerData(**mock_player_data_dict)):

        result = decode_player_data(b"encrypted")
        assert isinstance(result, PlayerData)
        assert result.account.uid == "4899748638"

def test_rank_translation():
    from config.ranks import get_rank_name
    assert get_rank_name(101) == "Bronze I"
    assert get_rank_name(701) == "Grandmaster"
    assert get_rank_name(999) == "Grandmaster" # >= 701
    assert get_rank_name(0) == "Unranked"
    assert get_rank_name(None) == "Unknown"

def test_iso_formatting():
    from core.decoder import format_iso
    assert format_iso(1641513600) == "2022-01-07T00:00:00Z"
    assert format_iso(0) is None
    assert format_iso(None) is None
