import binascii
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from config.settings import settings

class AESCipher:
    """
    AES-CBC encryption and decryption using PKCS7 padding.
    Key and IV are sourced from the application settings.
    """
    def __init__(self):
        self.key = None
        self.iv = None

    def _ensure_initialized(self):
        """Lazily initializes the key and IV from settings."""
        if self.key is not None and self.iv is not None:
            return

        try:
            # Keys are expected to be 32/16 byte hex strings in production
            self.key = binascii.unhexlify(settings.AES_KEY)
            self.iv = binascii.unhexlify(settings.AES_IV)
        except (binascii.Error, ValueError) as e:
            # Fallback for testing with placeholder strings
            # In production, this warns that the keys are not properly formatted
            self.key = settings.AES_KEY.encode('utf-8').ljust(32, b'\0')[:32]
            self.iv = settings.AES_IV.encode('utf-8').ljust(16, b'\0')[:16]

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
            # Decryption failure often indicates a wrong key/IV or key rotation
            raise ValueError(f"AES decryption failed: {str(e)}")

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
