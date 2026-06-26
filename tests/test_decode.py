import pytest
from unittest.mock import patch
from core.proto import encode_request, decode_response
from core.crypto import aes_encrypt, aes_decrypt
from core.decoder import decode_player_data
from api.schemas import PlayerData

def test_proto_encode_request():
    payload = encode_request("12345", "IND", "OB53")
    assert isinstance(payload, bytes)
    assert len(payload) > 0

def test_aes_round_trip(mock_settings):
    original = b"hello world protobuf data"
    encrypted = aes_encrypt(original)
    decrypted = aes_decrypt(encrypted)
    assert original == decrypted

def test_strategy_b_recursive_decode():
    # Construct a simple nested message manually
    # Field 1 (Account) -> Field 101 (UID) = "4899748638"
    # Tag 1, Type 2 (1 << 3 | 2 = 10)
    # Tag 101, Type 2 (101 << 3 | 2 = 810)

    uid_data = "4899748638".encode()
    # 101 << 3 | 2 = 810. In varint: 810 = 0x32A.
    # 0x2A | 0x80 = 0xAA, 0x06
    inner_tag = b'\xaa\x06'
    inner_msg = inner_tag + bytes([len(uid_data)]) + uid_data

    outer_tag = b'\x0a' # 1 << 3 | 2 = 10
    outer_msg = outer_tag + bytes([len(inner_msg)]) + inner_msg

    decoded = decode_response(outer_msg)
    assert 1 in decoded
    assert 101 in decoded[1]
    assert decoded[1][101] == uid_data

@patch("core.decoder.aes_decrypt")
def test_full_decode_success(mock_decrypt, mock_player_data_dict, mock_settings):
    # Mocking decrypt to return a simple byte string that decoder will "parse"
    mock_decrypt.return_value = b"raw_bytes"

    with patch("core.decoder.decode_response") as mock_proto_decode:
        # Structured mock to match decoder.py's safe_get logic
        mock_proto_decode.return_value = {
            1: {101: b"4899748638", 102: b"Nickname", 103: 60},
            2: {201: 104, 202: 2500},
            3: {
                301: {401: 10, 402: 2, 403: 30},
                302: {},
                303: {},
                304: {401: 20, 402: 10, 403: 40}
            },
            4: {}, 5: {}, 6: {}, 7: {}, 8: {}, 9: {}
        }

        result = decode_player_data(b"encrypted_data")
        assert isinstance(result, PlayerData)
        assert result.account.uid == "4899748638"
        assert result.rank.battle_royale.rank_code == 104
