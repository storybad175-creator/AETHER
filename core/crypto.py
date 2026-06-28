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
    Uses lazy initialization to handle placeholder settings gracefully.
    """
    def __init__(self):
        self.key = None
        self.iv = None
        self._initialized = False

    def _ensure_initialized(self):
        """Ensures that the AES key and IV are correctly loaded."""
        if self._initialized:
            return

        try:
            # AES_KEY should be a 32-byte (64-char) hex string
            # AES_IV should be a 16-byte (32-char) hex string
            self.key = binascii.unhexlify(settings.AES_KEY)
            self.iv = binascii.unhexlify(settings.AES_IV)
            self._initialized = True
        except (binascii.Error, ValueError) as e:
            logger.warning(f"Invalid AES hex configuration: {e}. Using placeholder fallback.")
            # Fallback for testing or if keys are not valid hex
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
