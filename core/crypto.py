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
    Key and IV are community-extracted from Garena Free Fire's native libraries.
    """
    def __init__(self):
        self._ensure_initialized()

    def _ensure_initialized(self):
        """
        Validates and initializes the AES key and IV from settings.
        Expects 64-character (32 byte) and 32-character (16 byte) hex strings.
        """
        try:
            # Keys are typically stored as HEX strings in .env for portability
            self.key = binascii.unhexlify(settings.AES_KEY)
            self.iv = binascii.unhexlify(settings.AES_IV)

            if len(self.key) != 32:
                raise ValueError(f"AES_KEY must be 32 bytes (found {len(self.key)})")
            if len(self.iv) != 16:
                raise ValueError(f"AES_IV must be 16 bytes (found {len(self.iv)})")

        except (binascii.Error, ValueError) as e:
            # For local development/placeholders, we might have non-hex or wrong length
            logger.warning(f"AES Key/IV initialization warning: {e}. Using mock/fallback for dev.")
            # FALLBACK (Mock/Placeholder) - DO NOT USE IN PRODUCTION
            self.key = settings.AES_KEY.encode('utf-8').ljust(32, b'\0')[:32]
            self.iv = settings.AES_IV.encode('utf-8').ljust(16, b'\0')[:16]

    def encrypt(self, raw: bytes) -> bytes:
        """Encrypts raw bytes using AES-CBC with PKCS7 padding."""
        try:
            cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
            return cipher.encrypt(pad(raw, AES.block_size))
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise FFError(ErrorCode.SERVICE_UNAVAILABLE, "Internal encryption error.")

    def decrypt(self, enc: bytes) -> bytes:
        """Decrypts encrypted bytes using AES-CBC and removes PKCS7 padding."""
        try:
            cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
            decrypted = cipher.decrypt(enc)
            return unpad(decrypted, AES.block_size)
        except (ValueError, KeyError) as e:
            # unpad raises ValueError if padding is incorrect
            logger.error("Decryption failed. Possible AES key rotation or corrupted payload.")
            raise FFError(
                ErrorCode.DECODE_ERROR,
                "Failed to decrypt Garena response. AES keys might have rotated.",
                extra={"possible_key_rotation": True, "action": "Update AES_KEY in .env"}
            )

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
