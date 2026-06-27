"""
Hand-crafted Strategy A fallback for PlayerResponse Protobuf message.
Mimics the structure of a protoc-generated _pb2 module.
"""

class PlayerResponse:
    """Protobuf message for the full player data response."""
    def __init__(self):
        self.raw_data: dict = {}

    def ParseFromString(self, data: bytes):
        """Deserializes the message into a field-ID keyed dictionary."""
        from core.proto import decode_response_raw
        self.raw_data = decode_response_raw(data)

    def SerializeToString(self) -> bytes:
        """Serializes the raw data back to bytes (Stub)."""
        # Not required for typical client-side response handling
        return b""
