class PlayerRequest:
    def __init__(self):
        self.uid = ""
        self.region = ""
        self.version = ""

    def SerializeToString(self):
        # Fallback to Strategy B
        from core.proto import encode_request_raw
        return encode_request_raw(self.uid, self.region, self.version)
