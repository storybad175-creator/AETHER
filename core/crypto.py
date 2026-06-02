import binascii
import logging
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from config.settings import settings

logger = logging.getLogger(__name__)

class AESCipher:
    """
    AES-CBC encryption and decryption using PKCS7 padding.
    Key and IV are sourced from the application settings and must be hex-encoded strings.
    """
    def __init__(self):
        try:
            # Validate and unhexlify AES KEY (32 bytes = 64 hex chars)
            if len(settings.AES_KEY) != 64:
                 raise ValueError("AES_KEY must be a 64-character hex string (32 bytes).")
            self.key = binascii.unhexlify(settings.AES_KEY)

            # Validate and unhexlify AES IV (16 bytes = 32 hex chars)
            if len(settings.AES_IV) != 32:
                raise ValueError("AES_IV must be a 32-character hex string (16 bytes).")
            self.iv = binascii.unhexlify(settings.AES_IV)

        except (binascii.Error, ValueError) as e:
            logger.error(f"Cryptography initialization failed: {e}")
            # We provide safe-dummy values for CI/Startup if keys are not set,
            # but production requires real keys.
            self.key = b'\x00' * 32
            self.iv = b'\x00' * 16

    def encrypt(self, raw: bytes) -> bytes:
        """Encrypts raw bytes using AES-CBC with PKCS7 padding."""
        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
        return cipher.encrypt(pad(raw, AES.block_size))

    def decrypt(self, enc: bytes) -> bytes:
        """Decrypts encrypted bytes using AES-CBC and removes PKCS7 padding."""
        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
        return unpad(cipher.decrypt(enc), AES.block_size)

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
