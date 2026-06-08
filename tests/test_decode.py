import pytest
from unittest.mock import patch
from core.crypto import aes_encrypt, aes_decrypt
from core.proto import encode_request, decode_response
from core.decoder import decode_player_data

def test_proto_encode():
    uid, region, version = "12345678", "IND", "OB53"
    data = encode_request(uid, region, version)
    assert isinstance(data, bytes)
    assert len(data) > 0

def test_aes_round_trip():
    payload = b"test protobuf payload"
    encrypted = aes_encrypt(payload)
    decrypted = aes_decrypt(encrypted)
    assert decrypted == payload

def test_full_decode(mock_player_data_dict):
    """Verifies that the decoder correctly maps a complex protobuf dictionary to Pydantic models."""
    with patch("core.decoder.aes_decrypt") as mock_decrypt:
        mock_decrypt.return_value = b"decrypted_bytes"
        with patch("core.decoder.decode_response") as mock_proto:
            mock_proto.return_value = mock_player_data_dict

            data = decode_player_data(b"encrypted_bytes")

            assert data.account.uid == "4899748638"
            assert data.account.nickname is not None
            assert data.rank.battle_royale.rank_name == "Platinum IV"
            assert data.rank.clash_squad.rank_name == "Gold III"
            assert data.stats.battle_royale.solo.kills == 3801
            assert data.stats.clash_squad["ranked"].wins == 198
            assert data.cosmetics.avatar_id == 102001
            assert data.pass_info.booyah_pass_level == 50
            assert data.pass_info.fire_pass_status == "Premium"

def test_rank_translation():
    from config.ranks import get_rank_name
    assert get_rank_name(601) == "Heroic"
    assert get_rank_name(101) == "Bronze I"
    assert get_rank_name(None) == "Unranked"
    assert get_rank_name(0) == "Unranked"

def test_recursive_strategy_b():
    """Checks that Strategy B correctly decodes nested messages based on field ID hints."""
    from core.proto import decode_response_raw, encode_varint

    # Construct a raw protobuf message with a nested field
    # Field 1 (Account) is a message. Tag = (1 << 3) | 2 = 10
    # Inside Field 1, Field 101 (UID) is a string. Tag = (101 << 3) | 2 = 810
    inner_data = encode_varint(810) + encode_varint(4) + b"1234"
    outer_data = encode_varint(10) + encode_varint(len(inner_data)) + inner_data

    decoded = decode_response_raw(outer_data)
    assert isinstance(decoded[1], dict)
    assert decoded[1][101] == b"1234"
