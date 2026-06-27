import struct
import logging
from typing import Any, Dict, List, Optional, Union
from config.fields import REQUEST_FIELD_MAP, RESPONSE_FIELD_MAP

logger = logging.getLogger(__name__)

# Try to import compiled proto classes (Strategy A)
try:
    from proto.compiled import request_pb2, player_pb2
    HAS_COMPILED = True
except (ImportError, AttributeError):
    HAS_COMPILED = False
    logger.info("Protoc compiled modules not found or incomplete. Falling back to Strategy B.")

# --- Strategy B: Raw Protobuf Parser ---

def encode_varint(value: int) -> bytes:
    """Encodes an integer into a protobuf varint."""
    if value < 0:
        # Protobuf varints for negative numbers are always 10 bytes (two's complement)
        value = (1 << 64) + value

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
    start_pos = pos
    while True:
        if pos >= len(data):
            raise IndexError("Unexpected end of data while decoding varint")
        b = data[pos]
        result |= (b & 0x7F) << shift
        pos += 1
        if not (b & 0x80):
            break
        shift += 7
        if shift >= 64:
            raise ValueError("Varint too long")

    return result, pos

def decode_response_raw(data: bytes) -> Dict[int, Any]:
    """
    Decodes a response using raw binary Strategy B (Tag-Length-Value).
    Handles repeated fields by collecting them into a list.
    """
    result = {}
    pos = 0
    while pos < len(data):
        try:
            tag, pos = decode_varint(data, pos)
        except (IndexError, ValueError):
            break

        field_id = tag >> 3
        wire_type = tag & 0x07

        val = None
        if wire_type == 0: # Varint
            val, pos = decode_varint(data, pos)
        elif wire_type == 1: # 64-bit
            if pos + 8 > len(data): break
            val = struct.unpack("<Q", data[pos:pos+8])[0]
            pos += 8
        elif wire_type == 2: # Length-delimited (String, Bytes, or Nested)
            length, pos = decode_varint(data, pos)
            if pos + length > len(data): break
            val = data[pos:pos+length]
            pos += length
        elif wire_type == 5: # 32-bit
            if pos + 4 > len(data): break
            val = struct.unpack("<I", data[pos:pos+4])[0]
            pos += 4
        else:
            # Skip unknown wire types (not common in this protocol)
            logger.warning(f"Unknown wire type {wire_type} at pos {pos-1}")
            break

        if field_id in result:
            if not isinstance(result[field_id], list):
                result[field_id] = [result[field_id]]
            result[field_id].append(val)
        else:
            result[field_id] = val

    return result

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
            logger.debug(f"Strategy A encoding failed: {e}. Falling back to Strategy B.")

    # Strategy B Fallback
    def pack_string(field_id: int, value: str) -> bytes:
        content = value.encode('utf-8')
        tag = (field_id << 3) | 2
        return encode_varint(tag) + encode_varint(len(content)) + content

    return pack_string(1, uid) + pack_string(2, region) + pack_string(3, version)

def decode_response(data: bytes) -> Dict[int, Any]:
    """
    Entry point for decoding player responses.
    Utilizes Strategy B to produce a field-ID keyed dictionary.
    """
    return decode_response_raw(data)

def message_to_dict(msg_obj) -> Dict[int, Any]:
    """Helper to convert a compiled proto message to a field-ID dict for the decoder."""
    # This is a stub for when Strategy A is fully active
    return {}
