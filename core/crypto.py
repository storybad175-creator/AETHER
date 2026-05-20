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
    Strictly validates that keys are valid hex strings.
    """
    def __init__(self):
        try:
            # Validate and unhexlify AES Key (32 bytes / 64 hex chars)
            if len(settings.AES_KEY) != 64:
                raise ValueError(f"AES_KEY must be exactly 64 hex characters (32 bytes). Got {len(settings.AES_KEY)}")
            self.key = binascii.unhexlify(settings.AES_KEY)

            # Validate and unhexlify AES IV (16 bytes / 32 hex chars)
            if len(settings.AES_IV) != 32:
                raise ValueError(f"AES_IV must be exactly 32 hex characters (16 bytes). Got {len(settings.AES_IV)}")
            self.iv = binascii.unhexlify(settings.AES_IV)

        except (binascii.Error, ValueError) as e:
            logger.critical(f"Cryptographic initialization failed: {e}")
            # We don't raise here to allow the app to start, but subsequent
            # encrypt/decrypt calls will fail.
            self.key = b""
            self.iv = b""

    def encrypt(self, raw: bytes) -> bytes:
        """Encrypts raw bytes using AES-CBC with PKCS7 padding."""
        if not self.key or not self.iv:
            raise FFError(ErrorCode.DECODE_ERROR, "AES Cipher not initialized correctly. Check .env")

        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
        return cipher.encrypt(pad(raw, AES.block_size))

    def decrypt(self, enc: bytes) -> bytes:
        """Decrypts encrypted bytes using AES-CBC and removes PKCS7 padding."""
        if not self.key or not self.iv:
            raise FFError(ErrorCode.DECODE_ERROR, "AES Cipher not initialized correctly. Check .env")

        try:
            cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
            return unpad(cipher.decrypt(enc), AES.block_size)
        except (ValueError, KeyError) as e:
            # unpad or decrypt can raise if padding is invalid or data is corrupted
            raise FFError(
                ErrorCode.DECODE_ERROR,
                f"AES decryption failed: {str(e)}",
                extra={"possible_key_rotation": True}
            )

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
