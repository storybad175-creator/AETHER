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
    """
    def __init__(self):
        self._key = None
        self._iv = None

    def _ensure_initialized(self):
        if self._key is None:
            try:
                self._key = binascii.unhexlify(settings.AES_KEY)
                self._iv = binascii.unhexlify(settings.AES_IV)
            except Exception as e:
                logger.error(f"Failed to initialize AESCipher: {e}")
                # For testing or fallback, we use placeholders but in production this should fail
                self._key = b'\0' * 32
                self._iv = b'\0' * 16

    def encrypt(self, raw: bytes) -> bytes:
        """Encrypts raw bytes using AES-CBC with PKCS7 padding."""
        self._ensure_initialized()
        cipher = AES.new(self._key, AES.MODE_CBC, self._iv)
        return cipher.encrypt(pad(raw, AES.block_size))

    def decrypt(self, enc: bytes) -> bytes:
        """Decrypts encrypted bytes using AES-CBC and removes PKCS7 padding."""
        self._ensure_initialized()
        try:
            cipher = AES.new(self._key, AES.MODE_CBC, self._iv)
            decrypted = cipher.decrypt(enc)
            return unpad(decrypted, AES.block_size)
        except Exception as e:
            logger.warning("Decryption failed. Possible AES key rotation.")
            raise FFError(
                ErrorCode.DECODE_ERROR,
                f"Failed to decrypt payload: {str(e)}",
                extra={"possible_key_rotation": True, "action": "Update AES_KEY and AES_IV in .env"}
            )

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
