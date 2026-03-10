import hashlib
import json
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
from typing import Dict, Any


class CryptoService:
    """加密服务 - 替代区块链的加密功能"""

    def __init__(self, key: bytes = None):
        if key is None:
            # 生成密钥（生产环境应从安全配置加载）
            password = b"privacy-compliance-system-secret-key"
            salt = b"privacy-salt-2024"
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=salt,
                iterations=100000,
            )
            key = base64.urlsafe_b64encode(kdf.derive(password))

        self.cipher_suite = Fernet(key)
        self.regulator_key = self._generate_regulator_key()

    def _generate_regulator_key(self) -> bytes:
        """生成监管密钥"""
        regulator_password = b"regulator-secret-key-2024"
        salt = b"regulator-salt-2024"
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return base64.urlsafe_b64encode(kdf.derive(regulator_password))

    def encrypt_data(self, data: Dict[str, Any]) -> str:
        """加密数据"""
        data_str = json.dumps(data, ensure_ascii=False)
        encrypted_data = self.cipher_suite.encrypt(data_str.encode())
        return base64.urlsafe_b64encode(encrypted_data).decode()

    def decrypt_data(self, encrypted_data: str) -> Dict[str, Any]:
        """解密数据"""
        encrypted_bytes = base64.urlsafe_b64decode(encrypted_data.encode())
        decrypted_bytes = self.cipher_suite.decrypt(encrypted_bytes)
        return json.loads(decrypted_bytes.decode())

    def encrypt_for_regulator(self, data: Dict[str, Any]) -> str:
        """为监管机构加密数据"""
        regulator_cipher = Fernet(self.regulator_key)
        data_str = json.dumps(data, ensure_ascii=False)
        encrypted_data = regulator_cipher.encrypt(data_str.encode())
        return base64.urlsafe_b64encode(encrypted_data).decode()

    def regulator_decrypt(self, encrypted_data: str) -> Dict[str, Any]:
        """监管机构解密数据"""
        regulator_cipher = Fernet(self.regulator_key)
        encrypted_bytes = base64.urlsafe_b64decode(encrypted_data.encode())
        decrypted_bytes = regulator_cipher.decrypt(encrypted_bytes)
        return json.loads(decrypted_bytes.decode())

    def generate_hash(self, data: Dict[str, Any]) -> str:
        """生成数据哈希（模拟区块链哈希）"""
        data_str = json.dumps(data, sort_keys=True, separators=(',', ':'))
        return hashlib.sha256(data_str.encode()).hexdigest()

    def generate_transaction_hash(self, transaction_data: Dict[str, Any]) -> str:
        """生成交易哈希"""
        hash_data = {
            "amount": transaction_data.get("amount"),
            "currency": transaction_data.get("currency"),
            "timestamp": transaction_data.get("timestamp"),
            "user_id": transaction_data.get("user_id")[:8] + "..."  # 部分隐藏
        }
        return self.generate_hash(hash_data)


# 全局加密服务实例
crypto_service = CryptoService()