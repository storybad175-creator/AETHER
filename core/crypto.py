import binascii
import logging
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from config.settings import settings

logger = logging.getLogger(__name__)

class AESCipher:
    """
    AES-CBC encryption and decryption using PKCS7 padding.

    CRITICAL: AES_KEY and AES_IV must be valid hex strings extracted
    from the Garena APK binary analysis (libil2cpp.so).
    - AES_KEY: 32-byte hex string (64 characters)
    - AES_IV: 16-byte hex string (32 characters)
    """
    def __init__(self):
        self._key = None
        self._iv = None

    def _ensure_initialized(self):
        """Lazy initialization to handle settings updates if necessary."""
        if self._key is None:
            try:
                self._key = binascii.unhexlify(settings.AES_KEY)
                self._iv = binascii.unhexlify(settings.AES_IV)
            except (binascii.Error, ValueError) as e:
                logger.error(f"AES Initialization Failed: Invalid hex in settings. {e}")
                # Use a dummy key to prevent crashes during initialization,
                # but it will fail on actual crypto operations.
                self._key = b"\x00" * 32
                self._iv = b"\x00" * 16

    def encrypt(self, raw: bytes) -> bytes:
        """Encrypts raw bytes using AES-CBC with PKCS7 padding."""
        self._ensure_initialized()
        cipher = AES.new(self._key, AES.MODE_CBC, self._iv)
        return cipher.encrypt(pad(raw, AES.block_size))

    def decrypt(self, enc: bytes) -> bytes:
        """Decrypts encrypted bytes using AES-CBC and removes PKCS7 padding."""
        self._ensure_initialized()
        cipher = AES.new(self._key, AES.MODE_CBC, self._iv)
        return unpad(cipher.decrypt(enc), AES.block_size)

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
