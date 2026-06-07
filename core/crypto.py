import binascii
import logging
from typing import Optional
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from config.settings import settings
from api.errors import FFError, ErrorCode

logger = logging.getLogger(__name__)

class AESCipher:
    """
    AES-CBC encryption and decryption using PKCS7 padding.
    Key and IV are sourced from the application settings as hex strings.
    """
    def __init__(self):
        self._key: Optional[bytes] = None
        self._iv: Optional[bytes] = None

    def _ensure_initialized(self):
        """Lazily initialize keys from settings to allow for test patching."""
        if self._key is not None and self._iv is not None:
            return

        try:
            # Strictly validate hex string format and byte lengths
            key_bytes = binascii.unhexlify(settings.AES_KEY)
            iv_bytes = binascii.unhexlify(settings.AES_IV)

            if len(key_bytes) != 32:
                raise ValueError(f"AES_KEY must be 32 bytes (64 hex chars), got {len(key_bytes)}")
            if len(iv_bytes) != 16:
                raise ValueError(f"AES_IV must be 16 bytes (32 hex chars), got {len(iv_bytes)}")

            self._key = key_bytes
            self._iv = iv_bytes

        except (binascii.Error, ValueError) as e:
            logger.critical(f"CRYPTO CONFIG ERROR: {str(e)}")
            raise FFError(
                ErrorCode.SERVICE_UNAVAILABLE,
                f"Crypto system not initialized: {str(e)}"
            )

    def encrypt(self, raw: bytes) -> bytes:
        """Encrypts raw bytes using AES-CBC with PKCS7 padding."""
        self._ensure_initialized()
        try:
            cipher = AES.new(self._key, AES.MODE_CBC, self._iv)
            return cipher.encrypt(pad(raw, AES.block_size))
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise FFError(ErrorCode.DECODE_ERROR, "Failed to encrypt request payload.")

    def decrypt(self, enc: bytes) -> bytes:
        """Decrypts encrypted bytes using AES-CBC and removes PKCS7 padding."""
        self._ensure_initialized()
        try:
            cipher = AES.new(self._key, AES.MODE_CBC, self._iv)
            return unpad(cipher.decrypt(enc), AES.block_size)
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise FFError(
                ErrorCode.DECODE_ERROR,
                "Failed to decrypt response payload. Possible AES key rotation.",
                extra={"possible_key_rotation": True}
            )

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
