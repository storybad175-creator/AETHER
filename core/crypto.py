import binascii
import logging
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from config.settings import settings
from api.errors import FFError, ErrorCode

logger = logging.getLogger(__name__)

class AESCipher:
    """
    AES-CBC encryption and decryption using PKCS7 padding.
    Key and IV are sourced from the application settings.
    Implements lazy initialization to handle dynamic setting updates.
    """
    def __init__(self):
        self.key = None
        self.iv = None
        self._initialized = False

    def _ensure_initialized(self):
        if self._initialized:
            return

        try:
            self.key = binascii.unhexlify(settings.AES_KEY)
            self.iv = binascii.unhexlify(settings.AES_IV)
            if len(self.key) != 32 or len(self.iv) != 16:
                raise ValueError("Invalid AES key or IV length.")
            self._initialized = True
        except (binascii.Error, ValueError) as e:
            logger.warning(f"AES initialization failed: {e}. Using fallback placeholders for testing.")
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
        try:
            cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
            return unpad(cipher.decrypt(enc), AES.block_size)
        except (ValueError, KeyError) as e:
            logger.error("Decryption failed. This often indicates an incorrect AES_KEY or AES_IV.")
            logger.warning("!!! POSSIBLE AES KEY ROTATION DETECTED !!!")
            logger.warning("Please update AES_KEY and AES_IV in your .env file with values from OB53 analysis.")
            raise FFError(
                ErrorCode.DECODE_ERROR,
                "Failed to decrypt Garena response. Check your AES constants.",
                extra={"possible_key_rotation": True, "action": "Update AES_KEY and AES_IV in .env"}
            )

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
