import pytest
from core.crypto import aes_encrypt, aes_decrypt
from core.proto import encode_request, decode_response, encode_varint
from core.decoder import decode_player_data
from api.schemas import PlayerData

def test_aes_round_trip():
    original = b"hello world 123"
    encrypted = aes_encrypt(original)
    decrypted = aes_decrypt(encrypted)
    assert decrypted == original

def test_proto_request_encode():
    encoded = encode_request("12345", "IND", "OB53")
    assert isinstance(encoded, bytes)
    assert len(encoded) > 0

def test_proto_response_decode_nested():
    # Construct a nested payload
    nickname_val = b"Test"
    tag_102_wire_2 = (102 << 3) | 2
    inner_payload = encode_varint(tag_102_wire_2) + encode_varint(len(nickname_val)) + nickname_val
    tag_1_wire_2 = (1 << 3) | 2
    outer_payload = encode_varint(tag_1_wire_2) + encode_varint(len(inner_payload)) + inner_payload

    decoded = decode_response(outer_payload)
    assert 1 in decoded
    assert isinstance(decoded[1], dict)
    assert decoded[1][102] == nickname_val

def test_full_player_decode(mock_encrypted_response):
    data = decode_player_data(mock_encrypted_response)
    assert isinstance(data, PlayerData)
    assert data.account.nickname == "Jules"
    assert data.rank.battle_royale.rank_name == "Heroic"
    assert data.stats.battle_royale.solo.matches == 100

def test_kd_zero_division():
    # Construct stats with 0 deaths
    kills = encode_varint((403 << 3) | 0) + encode_varint(10)
    deaths = encode_varint((404 << 3) | 0) + encode_varint(0)
    solo = kills + deaths

    solo_packed = encode_varint((301 << 3) | 2) + encode_varint(len(solo)) + solo
    stats = encode_varint((3 << 3) | 2) + encode_varint(len(solo_packed)) + solo_packed

    from core.crypto import aes_encrypt
    enc = aes_encrypt(stats)
    data = decode_player_data(enc)
    assert data.stats.battle_royale.solo.kd_ratio == 10.0

def test_rank_translation():
    from config.ranks import get_rank_name
    assert get_rank_name(19) == "Heroic"
    assert get_rank_name(1) == "Bronze I"
    assert get_rank_name(None) == "Unranked"
