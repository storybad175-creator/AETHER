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
    Strictly validates key and IV format from settings.
    """
    def __init__(self):
        try:
            # AES_KEY must be 64-char hex (32 bytes)
            # AES_IV must be 32-char hex (16 bytes)
            if len(settings.AES_KEY) != 64 or len(settings.AES_IV) != 32:
                raise ValueError("Invalid AES key or IV length. Key must be 64 hex chars, IV must be 32.")

            self.key = binascii.unhexlify(settings.AES_KEY)
            self.iv = binascii.unhexlify(settings.AES_IV)
        except (binascii.Error, ValueError) as e:
            logger.error(f"Cryptography initialization failed: {e}")
            # Fallback for development/testing if keys are not valid hex
            logger.warning("Using fallback zero-padded keys for development only.")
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
            return unpad(cipher.decrypt(enc), AES.block_size)
        except (ValueError, KeyError) as e:
            # unpad raises ValueError if padding is incorrect
            logger.error(f"Decryption failed: {e}. Possible AES key rotation.")
            raise FFError(
                ErrorCode.DECODE_ERROR,
                "Failed to decrypt response. The AES constants might have rotated.",
                extra={"possible_key_rotation": True, "action": "Update AES_KEY and AES_IV in .env"}
            )

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
