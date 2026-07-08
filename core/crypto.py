import binascii
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from config.settings import settings

class AESCipher:
    """
    AES-CBC encryption and decryption using PKCS7 padding.
    Key and IV are sourced from the application settings.
    Implements lazy initialization to handle settings updates.
    """
    def __init__(self):
        self.key = None
        self.iv = None

    def _ensure_initialized(self):
        """
        Lazily unhexlify keys from settings.
        These are typically extracted from Garena's libil2cpp.so binary
        during APK analysis of the network dispatcher layer.
        """
        if self.key is not None:
            return

        try:
            self.key = binascii.unhexlify(settings.aes_key)
            self.iv = binascii.unhexlify(settings.aes_iv)
        except binascii.Error:
            # Fallback for testing or if keys are not valid hex
            self.key = settings.aes_key.encode('utf-8').ljust(32, b'\0')[:32]
            self.iv = settings.aes_iv.encode('utf-8').ljust(16, b'\0')[:16]

    def encrypt(self, raw: bytes) -> bytes:
        """Encrypts raw bytes using AES-CBC with PKCS7 padding."""
        self._ensure_initialized()
        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
        return cipher.encrypt(pad(raw, AES.block_size))

    def decrypt(self, enc: bytes) -> bytes:
        """Decrypts encrypted bytes using AES-CBC and removes PKCS7 padding."""
        self._ensure_initialized()
        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
        return unpad(cipher.decrypt(enc), AES.block_size)

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
