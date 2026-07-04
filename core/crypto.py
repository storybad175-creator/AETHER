import binascii
import logging
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from config.settings import settings

logger = logging.getLogger(__name__)

class AESCipher:
    """
    AES-CBC encryption and decryption using PKCS7 padding.

    CRITICAL: The AES_KEY and AES_IV are community-extracted from
    Garena Free Fire APK binary analysis (libil2cpp.so).
    These MUST be 32-byte and 16-byte hex strings respectively in the .env file.

    If decryption fails but encryption logic is sound, it likely means
    Garena has rotated the keys in the latest OB update.
    """
    def __init__(self):
        self.key = None
        self.iv = None
        self._initialized = False

    def _ensure_initialized(self):
        """Lazy initialization to handle settings updates and hex conversion."""
        if self._initialized:
            return

        try:
            self.key = binascii.unhexlify(settings.AES_KEY)
            self.iv = binascii.unhexlify(settings.AES_IV)

            if len(self.key) != 32 or len(self.iv) != 16:
                raise ValueError("AES_KEY must be 32 bytes (64 hex chars) and AES_IV must be 16 bytes (32 hex chars).")

            self._initialized = True
        except (binascii.Error, ValueError) as e:
            logger.error(f"CRYPTO ERROR: Invalid AES key or IV format. {e}")
            logger.warning("Using fallback placeholder keys for development/testing ONLY.")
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
        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
        try:
            return unpad(cipher.decrypt(enc), AES.block_size)
        except ValueError as e:
            # This often indicates a padding error, which in this context
            # usually means the wrong key was used (key rotation).
            raise ValueError(f"Decryption failed (possible key rotation): {e}")

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
