import binascii
import logging
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from config.settings import settings

logger = logging.getLogger(__name__)

class AESCipher:
    """
    AES-CBC encryption and decryption using PKCS7 padding.
    Key and IV are sourced from the application settings.
    Uses lazy initialization to handle setting updates.
    """
    def __init__(self):
        self.key = None
        self.iv = None
        self._initialized = False

    def _ensure_initialized(self):
        """Ensures key and IV are loaded and converted from hex."""
        if self._initialized:
            return

        try:
            self.key = binascii.unhexlify(settings.AES_KEY)
            self.iv = binascii.unhexlify(settings.AES_IV)

            if len(self.key) != 32:
                logger.warning(f"AES_KEY length is {len(self.key)} bytes, expected 32. Padding/Truncating.")
                self.key = self.key.ljust(32, b'\0')[:32]
            if len(self.iv) != 16:
                logger.warning(f"AES_IV length is {len(self.iv)} bytes, expected 16. Padding/Truncating.")
                self.iv = self.iv.ljust(16, b'\0')[:16]

            self._initialized = True
        except (binascii.Error, ValueError) as e:
            logger.error(f"Failed to hex-decode AES_KEY or AES_IV: {e}. Using raw bytes fallback.")
            # Fallback for testing or if keys are not hex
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
