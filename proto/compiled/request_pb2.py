# Hand-crafted to mimic protoc output for Strategy A fallback
class PlayerRequest:
    def __init__(self):
        self.uid = ""
        self.region = ""
        self.version = ""

    def SerializeToString(self) -> bytes:
        from core.proto import encode_request_raw
        return encode_request_raw(self.uid, self.region, self.version)

    def ParseFromString(self, data: bytes):
        from core.proto import decode_response_raw
        res = decode_response_raw(data)
        self.uid = res.get(1, "")
        self.region = res.get(2, "")
        self.version = res.get(3, "")
