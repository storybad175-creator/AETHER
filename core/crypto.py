import binascii
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from config.settings import settings

class AESCipher:
    """
    AES-CBC encryption and decryption using PKCS7 padding.
    Key and IV are sourced from the application settings.
    Uses lazy initialization to handle placeholder settings gracefully.
    """
    def __init__(self):
        self.key = None
        self.iv = None
        self._initialized = False

    def _ensure_initialized(self):
        if self._initialized:
            return

        try:
            # Attempt to unhexlify provided strings
            self.key = binascii.unhexlify(settings.AES_KEY)
            self.iv = binascii.unhexlify(settings.AES_IV)
        except (binascii.Error, ValueError):
            # Fallback for testing or if keys are still placeholders
            # In production, this would likely cause decryption to fail
            self.key = settings.AES_KEY.encode('utf-8').ljust(32, b'\0')[:32]
            self.iv = settings.AES_IV.encode('utf-8').ljust(16, b'\0')[:16]

        self._initialized = True

    def encrypt(self, raw: bytes) -> bytes:
        """Encrypts raw bytes using AES-CBC with PKCS7 padding."""
        self._ensure_initialized()
        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
        return cipher.encrypt(pad(raw, AES.block_size))

    def decrypt(self, enc: bytes) -> bytes:
        """Decrypts encrypted bytes using AES-CBC and removes PKCS7 padding."""
        self._ensure_initialized()
        try:
            cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
            return unpad(cipher.decrypt(enc), AES.block_size)
        except (ValueError, KeyError) as e:
            from api.errors import FFError, ErrorCode
            # FM-04: AES Key Rotation Detection
            raise FFError(
                ErrorCode.DECODE_ERROR,
                f"Decryption failed. Check AES_KEY and AES_IV in .env. Error: {str(e)}",
                extra={"possible_key_rotation": True, "action": "Update AES_KEY and AES_IV in .env"}
            )

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
