from __future__ import annotations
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
    Key and IV are community-extracted from Garena APK analysis.
    """
    def __init__(self):
        self._initialized = False
        self.key = b""
        self.iv = b""
        self._ensure_initialized()

    def _ensure_initialized(self):
        if self._initialized:
            return

        try:
            # Keys must be provided as 32-byte (64 char) and 16-byte (32 char) hex strings
            self.key = binascii.unhexlify(settings.AES_KEY)
            self.iv = binascii.unhexlify(settings.AES_IV)

            if len(self.key) != 32 or len(self.iv) != 16:
                raise ValueError("Invalid key or IV length")

            self._initialized = True
        except (binascii.Error, ValueError):
            logger.warning("────────────────────────────────────────────────────────────────")
            logger.warning("WARNING: INVALID OR PLACEHOLDER AES KEYS DETECTED in .env")
            logger.warning("Decryption will fail. Please update AES_KEY and AES_IV.")
            logger.warning("────────────────────────────────────────────────────────────────")
            # Fallback to dummy values to prevent crash at boot, but logic will fail later
            self.key = b"\x00" * 32
            self.iv = b"\x00" * 16

    def encrypt(self, raw: bytes) -> bytes:
        """Encrypts raw bytes using AES-CBC with PKCS7 padding."""
        self._ensure_initialized()
        try:
            cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
            return cipher.encrypt(pad(raw, AES.block_size))
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise FFError(ErrorCode.DECODE_ERROR, "Failed to encrypt request payload.")

    def decrypt(self, enc: bytes) -> bytes:
        """Decrypts encrypted bytes using AES-CBC and removes PKCS7 padding."""
        self._ensure_initialized()
        try:
            cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
            return unpad(cipher.decrypt(enc), AES.block_size)
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise FFError(
                ErrorCode.DECODE_ERROR,
                "Failed to decrypt Garena response. Check your AES_KEY and AES_IV in .env.",
                extra={"possible_key_rotation": True}
            )

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
