import pytest
from core.proto import encode_request, decode_response, encode_varint

def test_proto_encode():
    payload = encode_request("12345678", "IND", "OB53")
    assert isinstance(payload, bytes)
    assert len(payload) > 0

def test_proto_response_decode_simple():
    # Field 101: Tag (101 << 3 | 2) = 810 (0x32A)
    # Varint 810 -> 0xAA 0x06
    uid_val = b"4899748638"
    payload = b"\xaa\x06" + encode_varint(len(uid_val)) + uid_val

    decoded = decode_response(payload)
    assert decoded[101] == uid_val

def test_proto_response_decode_nested():
    # Construct a nested payload
    # Field 1 (AccountInfo): Tag (1 << 3 | 2) = 10
    # Inside AccountInfo: Field 102 (nickname): Tag (102 << 3 | 2) = 818
    nickname_val = b"Test"
    inner_payload = b"\xb2\x06" + encode_varint(len(nickname_val)) + nickname_val
    outer_payload = b"\x0a" + encode_varint(len(inner_payload)) + inner_payload

    decoded = decode_response(outer_payload)
    assert 1 in decoded
    # Now that we have recursive decoding, this should be a dict
    assert isinstance(decoded[1], dict)
    assert decoded[1][102] == b"Test"

def test_rank_translation():
    from config.ranks import get_rank_name
    assert get_rank_name(601) == "Heroic"
    assert get_rank_name(101) == "Bronze I"
    assert get_rank_name(None) == "Unranked"
