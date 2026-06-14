from __future__ import annotations
import struct
import logging
from typing import Any, Dict, List, Optional, Union

logger = logging.getLogger(__name__)

# Try to import compiled proto classes (Strategy A)
try:
    from proto.compiled import request_pb2, player_pb2
    # Check if they are real implementations or just stubs
    HAS_COMPILED = hasattr(request_pb2, "PlayerRequest") and hasattr(request_pb2.PlayerRequest, "SerializeToString")
except (ImportError, AttributeError):
    HAS_COMPILED = False
    logger.info("Protoc compiled modules not found. Using raw Strategy B parser.")

# --- Strategy B: Raw Protobuf Parser ---

def encode_varint(value: int) -> bytes:
    """Encodes an integer into a protobuf varint."""
    result = bytearray()
    while True:
        bits = value & 0x7F
        value >>= 7
        if value:
            result.append(bits | 0x80)
        else:
            result.append(bits)
            break
    return bytes(result)

def decode_varint(data: bytes, pos: int) -> tuple[int, int]:
    """Decodes a protobuf varint from bytes at a given position."""
    result = 0
    shift = 0
    while True:
        if pos >= len(data):
            raise IndexError("Truncated varint")
        b = data[pos]
        result |= (b & 0x7F) << shift
        pos += 1
        if not (b & 0x80):
            break
        shift += 7
    return result, pos

def encode_request_raw(uid: str, region: str, version: str) -> bytes:
    """Encodes a request using raw binary Strategy B."""
    def pack_string(field_id: int, value: str) -> bytes:
        data = value.encode('utf-8')
        tag = (field_id << 3) | 2 # Wire type 2: Length-delimited
        return encode_varint(tag) + encode_varint(len(data)) + data

    return pack_string(1, uid) + pack_string(2, region) + pack_string(3, version)

def decode_response_raw(data: bytes) -> Dict[int, Any]:
    """
    Decodes a response using raw binary Strategy B.
    Supports recursive message decoding for identified field IDs.
    """
    result: Dict[int, Any] = {}
    pos = 0
    while pos < len(data):
        try:
            tag, pos = decode_varint(data, pos)
        except IndexError:
            break

        field_id = tag >> 3
        wire_type = tag & 0x07

        if wire_type == 0: # Varint
            val, pos = decode_varint(data, pos)
            _add_to_result(result, field_id, val)
        elif wire_type == 1: # 64-bit
            if pos + 8 > len(data): break
            val = struct.unpack("<Q", data[pos:pos+8])[0]
            _add_to_result(result, field_id, val)
            pos += 8
        elif wire_type == 2: # Length-delimited
            length, pos = decode_varint(data, pos)
            if pos + length > len(data): break
            val = data[pos:pos+length]
            pos += length

            # Heuristic: If it's a known nested message ID, decode it recursively
            # Top-level: 1:Account, 2:Rank, 3:Stats, 4:Social, 5:Pet, 6:Cosmetics, 7:Pass, 8:Credit, 9:Ban
            # Stats sub-fields: 301:Solo, 302:Duo, 303:Squad, 304:CS
            if field_id in {1, 2, 3, 4, 5, 6, 7, 8, 9, 301, 302, 303, 304}:
                try:
                    decoded_inner = decode_response_raw(val)
                    if decoded_inner:
                        val = decoded_inner
                except Exception:
                    pass

            _add_to_result(result, field_id, val)
        elif wire_type == 5: # 32-bit
            if pos + 4 > len(data): break
            val = struct.unpack("<I", data[pos:pos+4])[0]
            _add_to_result(result, field_id, val)
            pos += 4
        else:
            break

    return result

def _add_to_result(result: Dict[int, Any], field_id: int, val: Any):
    if field_id in result:
        if not isinstance(result[field_id], list):
            result[field_id] = [result[field_id]]
        result[field_id].append(val)
    else:
        result[field_id] = val

# --- Public API ---

def encode_request(uid: str, region: str, version: str) -> bytes:
    """Entry point for encoding player requests."""
    if HAS_COMPILED:
        try:
            req = request_pb2.PlayerRequest()
            req.uid = uid
            req.region = region
            req.version = version
            return req.SerializeToString()
        except Exception as e:
            logger.warning(f"Strategy A encoding failed: {e}. Falling back to Strategy B.")

    return encode_request_raw(uid, region, version)

def decode_response(data: bytes) -> Dict[int, Any]:
    """Entry point for decoding player responses."""
    return decode_response_raw(data)
