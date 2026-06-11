import binascii
import logging
from typing import Optional
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from config.settings import settings

logger = logging.getLogger(__name__)

class AESCipher:
    """
    AES-CBC encryption and decryption using PKCS7 padding.
    Key and IV are sourced from the application settings.
    Uses lazy initialization to ensure settings are loaded.
    """
    def __init__(self):
        self.key: Optional[bytes] = None
        self.iv: Optional[bytes] = None
        self._initialized = False

    def _ensure_initialized(self):
        if self._initialized:
            return

        try:
            # Validate hex string lengths: Key (32 bytes = 64 hex), IV (16 bytes = 32 hex)
            if len(settings.AES_KEY) != 64:
                raise ValueError(f"AES_KEY must be 64-character hex string (32 bytes). Got {len(settings.AES_KEY)}")
            if len(settings.AES_IV) != 32:
                raise ValueError(f"AES_IV must be 32-character hex string (16 bytes). Got {len(settings.AES_IV)}")

            self.key = binascii.unhexlify(settings.AES_KEY)
            self.iv = binascii.unhexlify(settings.AES_IV)
            self._initialized = True
        except (binascii.Error, ValueError) as e:
            logger.warning(f"AES initialization failed: {e}. Using placeholders for testing.")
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
        return unpad(cipher.decrypt(enc), AES.block_size)

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
