import struct
import logging
from typing import Any, Dict, List, Optional, Union
from config.fields import REQUEST_FIELD_MAP, RESPONSE_FIELD_MAP

logger = logging.getLogger(__name__)

# Try to import compiled proto classes (Strategy A)
try:
    from proto.compiled import request_pb2, player_pb2
    # Check if they are the real deal or just our functional stubs
    HAS_COMPILED = hasattr(request_pb2, "PlayerRequest") and hasattr(request_pb2.PlayerRequest, "SerializeToString")
except (ImportError, AttributeError):
    HAS_COMPILED = False
    logger.info("Protoc compiled modules not found. Using raw Strategy B parser.")

def message_to_dict(obj) -> Dict[int, Any]:
    """
    Converts a Strategy A (compiled) Protobuf object into a field ID-keyed dictionary
    to maintain a unified interface for the decoder.
    """
    result = {}
    # If it's one of our stubs, it might not have ListFields
    if not hasattr(obj, "ListFields"):
        return {}

    for field, value in obj.ListFields():
        # Handle nested messages recursively
        if hasattr(value, "ListFields"):
            result[field.number] = message_to_dict(value)
        elif isinstance(value, list):
            # Handle repeated fields
            res_list = []
            for item in value:
                if hasattr(item, "ListFields"):
                    res_list.append(message_to_dict(item))
                else:
                    res_list.append(item)
            result[field.number] = res_list
        else:
            result[field.number] = value
    return result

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
    Supports nested messages by returning a Dict[int, Any].
    Recursive for identified message field IDs (1-9, 301-304).
    """
    result = {}
    pos = 0
    while pos < len(data):
        try:
            tag, pos = decode_varint(data, pos)
        except IndexError:
            break # Reached end of data

        field_id = tag >> 3
        wire_type = tag & 0x07

        if wire_type == 0: # Varint
            val, pos = decode_varint(data, pos)
            result[field_id] = val
        elif wire_type == 1: # 64-bit
            result[field_id] = struct.unpack("<Q", data[pos:pos+8])[0]
            pos += 8
        elif wire_type == 2: # Length-delimited (String, Bytes, or Nested)
            length, pos = decode_varint(data, pos)
            val = data[pos:pos+length]
            pos += length

            # Recursive decoding for identified nested message field IDs
            if field_id in range(1, 10) or field_id in range(301, 305):
                try:
                    val = decode_response_raw(val)
                except Exception:
                    pass # Keep as raw bytes if recursive decode fails

            if field_id in result:
                # Handle repeated fields
                if not isinstance(result[field_id], list):
                    result[field_id] = [result[field_id]]
                result[field_id].append(val)
            else:
                result[field_id] = val
        elif wire_type == 5: # 32-bit
            result[field_id] = struct.unpack("<I", data[pos:pos+4])[0]
            pos += 4
        else:
            raise ValueError(f"Unsupported wire type: {wire_type}")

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
            logger.warning(f"Strategy A encoding failed: {e}. Falling back to Strategy B.")

    return encode_request_raw(uid, region, version)

def decode_response(data: bytes) -> Dict[int, Any]:
    """Entry point for decoding player responses."""
    # We prioritize Strategy B as it is more robust for blackbox field mapping.
    # Strategy A (compiled) is useful if we have a full .proto, but here we
    # mostly deal with unknown or evolving field IDs.
    return decode_response_raw(data)
