import struct
import logging
from typing import Any, Dict, List, Optional, Union

logger = logging.getLogger(__name__)

# Try to import compiled proto classes (Strategy A)
try:
    from proto.compiled import request_pb2, player_pb2
    HAS_COMPILED = hasattr(request_pb2, "PlayerRequest") and hasattr(player_pb2, "PlayerData")
except (ImportError, AttributeError):
    HAS_COMPILED = False
    logger.info("Protoc compiled modules not found. Using raw Strategy B parser.")

# --- Strategy B: Raw Protobuf Parser (Varint, Tag-Length-Value) ---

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
    """
    result = {}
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
            result[field_id] = val
        elif wire_type == 1: # 64-bit
            result[field_id] = struct.unpack("<Q", data[pos:pos+8])[0]
            pos += 8
        elif wire_type == 2: # Length-delimited
            length, pos = decode_varint(data, pos)
            val = data[pos:pos+length]
            pos += length

            if field_id in result:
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

def message_to_dict(message) -> Dict[int, Any]:
    """Converts a Protobuf message object to a dictionary indexed by field IDs."""
    result = {}
    for descriptor, value in message.ListFields():
        field_id = descriptor.number
        if descriptor.type == descriptor.TYPE_MESSAGE:
            if descriptor.label == descriptor.LABEL_REPEATED:
                result[field_id] = [message_to_dict(v) for v in value]
            else:
                result[field_id] = message_to_dict(value)
        else:
            result[field_id] = value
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
        except Exception:
            pass

    return encode_request_raw(uid, region, version)

def decode_response(data: bytes) -> Dict[int, Any]:
    """Entry point for decoding player responses."""
    if HAS_COMPILED:
        try:
            player_data = player_pb2.PlayerData()
            player_data.ParseFromString(data)
            return message_to_dict(player_data)
        except Exception as e:
            logger.warning(f"Strategy A decoding failed: {e}. Falling back to Strategy B.")

    return decode_response_raw(data)
