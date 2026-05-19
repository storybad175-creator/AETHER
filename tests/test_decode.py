from __future__ import annotations
import pytest
from core.crypto import aes_encrypt, aes_decrypt
from core.proto import encode_request, decode_response, encode_varint
from core.decoder import decode_player_data, format_iso_timestamp
from api.schemas import PlayerData
from api.errors import FFError, ErrorCode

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

def test_rank_translation():
    from config.ranks import get_rank_name
    assert get_rank_name(601) == "Heroic"
    assert get_rank_name(101) == "Bronze I"
    assert get_rank_name(None) == "Unknown"

def test_timestamp_formatting():
    assert format_iso_timestamp(1641513600) == "2022-01-07T00:00:00Z"
    assert format_iso_timestamp(0) is None
    assert format_iso_timestamp(None) is None

def test_aes_key_rotation_detection():
    # Provide garbage data that will fail PKCS7 unpadding
    garbage = b"this is not encrypted properly"
    with pytest.raises(FFError) as exc:
        decode_player_data(garbage)
    assert exc.value.code == ErrorCode.DECODE_ERROR
    assert exc.value.extra.get("possible_key_rotation") is True
