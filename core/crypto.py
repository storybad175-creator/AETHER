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
    Key extraction involves binary analysis of Free Fire APK (libil2cpp.so).
    """
    def __init__(self):
        try:
            # AES_KEY must be 64 chars hex (32 bytes), AES_IV must be 32 chars hex (16 bytes)
            self.key = binascii.unhexlify(settings.AES_KEY)
            self.iv = binascii.unhexlify(settings.AES_IV)

            if len(self.key) != 32:
                raise ValueError("AES_KEY must be 32 bytes (64 hex characters)")
            if len(self.iv) != 16:
                raise ValueError("AES_IV must be 16 bytes (32 hex characters)")

        except (binascii.Error, ValueError) as e:
            logger.error(f"Invalid AES configuration: {e}")
            # Fallback for testing ONLY - do not use in production
            self.key = b'\x00' * 32
            self.iv = b'\x00' * 16

    def encrypt(self, raw: bytes) -> bytes:
        """Encrypts raw bytes using AES-CBC with PKCS7 padding."""
        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
        return cipher.encrypt(pad(raw, AES.block_size))

    def decrypt(self, enc: bytes) -> bytes:
        """Decrypts encrypted bytes using AES-CBC and removes PKCS7 padding."""
        try:
            cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
            return unpad(cipher.decrypt(enc), AES.block_size)
        except (ValueError, KeyError) as e:
            logger.error("AES Decryption failed. This often indicates an incorrect AES_KEY or AES_IV.")
            raise FFError(
                ErrorCode.DECODE_ERROR,
                "AES decryption failed. Possible key rotation.",
                extra={"possible_key_rotation": True, "action": "Update AES_KEY and AES_IV in .env"}
            )

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
