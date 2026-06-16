import binascii
import logging
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from config.settings import settings

logger = logging.getLogger(__name__)

class AESCipher:
    """
    AES-CBC encryption and decryption using PKCS7 padding.
    Key and IV are sourced from the application settings with lazy initialization.
    """
    def __init__(self):
        self._key = None
        self._iv = None
        self._initialized = False

    def _ensure_initialized(self):
        if self._initialized:
            return

        try:
            self._key = binascii.unhexlify(settings.AES_KEY)
            self._iv = binascii.unhexlify(settings.AES_IV)
            if len(self._key) != 32 or len(self._iv) != 16:
                raise ValueError("Invalid AES key or IV length.")
        except (binascii.Error, ValueError):
            # Fallback for testing or if keys are unpatched placeholders
            logger.warning("Using fallback AES key/IV due to unpatched or invalid settings.")
            self._key = settings.AES_KEY.encode('utf-8').ljust(32, b'\0')[:32]
            self._iv = settings.AES_IV.encode('utf-8').ljust(16, b'\0')[:16]

        self._initialized = True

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
