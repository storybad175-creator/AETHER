"""
Hand-crafted Strategy A fallback for PlayerRequest Protobuf message.
Mimics the structure of a protoc-generated _pb2 module.
"""

class PlayerRequest:
    """Protobuf message for requesting player data."""
    def __init__(self):
        self.uid: str = ""
        self.region: str = ""
        self.version: str = ""

    def SerializeToString(self) -> bytes:
        """Serializes the message to Protobuf binary format using Strategy B logic."""
        from core.proto import encode_varint

        def pack_string(field_id: int, value: str) -> bytes:
            content = value.encode('utf-8')
            tag = (field_id << 3) | 2
            return encode_varint(tag) + encode_varint(len(content)) + content

        return (
            pack_string(1, self.uid) +
            pack_string(2, self.region) +
            pack_string(3, self.version)
        )

    def ParseFromString(self, data: bytes):
        """Deserializes the message from Protobuf binary format."""
        from core.proto import decode_response_raw
        decoded = decode_response_raw(data)
        self.uid = decoded.get(1, b"").decode('utf-8') if isinstance(decoded.get(1), bytes) else str(decoded.get(1, ""))
        self.region = decoded.get(2, b"").decode('utf-8') if isinstance(decoded.get(2), bytes) else str(decoded.get(2, ""))
        self.version = decoded.get(3, b"").decode('utf-8') if isinstance(decoded.get(3), bytes) else str(decoded.get(3, ""))
