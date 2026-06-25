# Hand-crafted to mimic protoc output for Strategy A fallback
class PlayerResponse:
    def __init__(self):
        self.account = None
        self.rank = None
        self.stats = None
        # ... other fields populated via __dict__ by the decoder if needed

    def ParseFromString(self, data: bytes):
        # We primarily use Strategy B (core/decoder.py) for the complex response.
        pass
