import pytest
from core.crypto import aes_encrypt, aes_decrypt
from core.proto import encode_request, decode_response, encode_varint, decode_varint_list
from core.decoder import decode_player_data
from api.schemas import PlayerData
from api.errors import FFError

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
    # Field 1 (AccountInfo): Tag (1 << 3 | 2) = 10
    # Inside AccountInfo: Field 102 (nickname): Tag (102 << 3 | 2) = 818
    nickname_val = b"Test"
    inner_payload = b"\xb2\x06" + encode_varint(len(nickname_val)) + nickname_val
    outer_payload = b"\x0a" + encode_varint(len(inner_payload)) + inner_payload

    decoded = decode_response(outer_payload)
    assert 1 in decoded
    assert isinstance(decoded[1], bytes)

    inner_decoded = decode_response(decoded[1])
    assert inner_decoded[102] == nickname_val

def test_varint_list():
    data = encode_varint(100) + encode_varint(200) + encode_varint(300)
    decoded = decode_varint_list(data)
    assert decoded == [100, 200, 300]

def test_rank_translation():
    from config.ranks import get_rank_name
    assert get_rank_name(601) == "Heroic"
    assert get_rank_name(101) == "Bronze I"
    assert get_rank_name(None) == "Unknown"

def test_full_decode_mock():
    # Construct a minimal valid encrypted protobuf for decode_player_data
    # 1: account { 101: "12345", 102: "Nick" }
    # Tag for field 101: (101 << 3) | 2 = 810. Varint 810 = \xaa\x06
    # Tag for field 102: (102 << 3) | 2 = 818. Varint 818 = \xb2\x06
    acc_inner = b"\xaa\x06\x0512345" + b"\xb2\x06\x04Nick"
    payload = b"\x0a" + encode_varint(len(acc_inner)) + acc_inner

    # 2: rank { 201: 601, 202: 3200 }
    rank_inner = b"\xc8\x0c" + encode_varint(601) + b"\xd0\x0c" + encode_varint(3200)
    payload += b"\x12" + encode_varint(len(rank_inner)) + rank_inner

    # 3: stats
    # 6: cosmetics { 705: [1, 2, 3] packed }
    # Tag for field 705: (705 << 3) | 2 = 5642. Varint 5642 = \x8a\x2c
    cosm_inner = b"\x8a\x2c\x03\x01\x02\x03"
    payload += b"\x32" + encode_varint(len(cosm_inner)) + cosm_inner

    encrypted = aes_encrypt(payload)
    data = decode_player_data(encrypted)

    assert isinstance(data, PlayerData)
    assert data.account.uid == "12345"
    assert data.account.nickname == "Nick"
    assert data.rank.battle_royale.rank_name == "Heroic"
    assert data.cosmetics.equipped_outfit_ids == [1, 2, 3]

def test_decode_aes_failure():
    with pytest.raises(FFError) as excinfo:
        decode_player_data(b"invalid encrypted data")
    assert "key rotation" in excinfo.value.message
    assert excinfo.value.extra["possible_key_rotation"] is True
