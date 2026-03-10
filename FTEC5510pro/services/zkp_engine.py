import hashlib
import json
from typing import Dict, Any, Tuple
import base64
from datetime import datetime
import logging
from services.crypto_service import crypto_service

logger = logging.getLogger(__name__)


class ZKPEngine:
    """零知识证明引擎 - 简化实现"""

    def __init__(self):
        self.compliance_rules = {
            "max_amount": 1000000.0,
            "allowed_currencies": ["HKD", "USD", "CNY"],
            "daily_limit": 50000.0,
            "kyc_requirements": {
                "standard": {"max_single": 10000.0, "daily_total": 50000.0},
                "enhanced": {"max_single": 1000000.0, "daily_total": 5000000.0}
            }
        }
        logger.info("ZKP引擎初始化完成")

    def generate_kyc_credential(self, kyc_data: Dict[str, Any]) -> Tuple[str, str]:
        """生成KYC匿名凭证"""
        try:
            # 1. 验证KYC数据完整性
            required_fields = ["full_name", "id_number", "country", "risk_level"]
            for field in required_fields:
                if field not in kyc_data:
                    raise ValueError(f"缺少必要字段: {field}")

            # 2. 生成数据哈希
            data_hash = crypto_service.generate_hash(kyc_data)

            # 3. 创建匿名凭证
            credential_data = {
                "credential_id": f"cred_{int(datetime.utcnow().timestamp())}",
                "user_hash": data_hash[:16] + "..." + data_hash[-8:],  # 部分显示
                "compliance_attributes": {
                    "country": kyc_data.get("country"),
                    "risk_level": kyc_data.get("risk_level", "medium"),
                    "kyc_level": kyc_data.get("kyc_level", "standard"),
                    "is_verified": True
                },
                "issuer": "HK_Certification_Authority",
                "issue_date": datetime.utcnow().isoformat(),
                "expiry_date": "2025-12-31",  # 凭证有效期
                "version": "1.0"
            }

            # 4. 加密凭证数据
            encrypted_credential = crypto_service.encrypt_data(credential_data)

            logger.info(f"KYC凭证生成成功: {credential_data['credential_id']}")
            return encrypted_credential, data_hash

        except Exception as e:
            logger.error(f"生成KYC凭证失败: {e}")
            raise

    def verify_transaction_compliance(self, transaction_data: Dict[str, Any],
                                      zk_proof: str) -> Dict[str, Any]:
        """验证交易合规性"""
        try:
            # 1. 解析ZK证明
            proof_data = self._parse_zk_proof(zk_proof)
            if not proof_data.get("valid", False):
                return {
                    "compliant": False,
                    "reason": "无效的ZK证明",
                    "public_output": {}
                }

            # 2. 验证交易金额
            amount = float(transaction_data.get("amount", 0))
            if amount <= 0:
                return {
                    "compliant": False,
                    "reason": "交易金额必须大于0",
                    "public_output": {}
                }

            # 3. 检查交易限制
            compliance_check = self._check_compliance_rules(amount, proof_data)

            # 4. 生成公开输出
            public_output = {
                "transaction_id": proof_data.get("proof_id"),
                "amount_compliant": compliance_check["amount_valid"],
                "currency_compliant": compliance_check["currency_valid"],
                "max_allowed_amount": self.compliance_rules["max_amount"],
                "actual_amount": amount,
                "compliance_level": compliance_check["compliance_level"],
                "timestamp": datetime.utcnow().isoformat()
            }

            result = {
                "compliant": compliance_check["overall_valid"],
                "public_output": public_output,
                "details": compliance_check
            }

            if not result["compliant"]:
                result["reason"] = compliance_check.get("violations", ["未知原因"])

            logger.info(f"交易合规验证: {result['compliant']}")
            return result

        except Exception as e:
            logger.error(f"交易合规验证失败: {e}")
            return {
                "compliant": False,
                "reason": f"验证错误: {str(e)}",
                "public_output": {}
            }

    def generate_transaction_proof(self, transaction_data: Dict[str, Any],
                                   user_credential: str) -> str:
        """生成交易ZK证明"""
        try:
            # 1. 验证用户凭证
            credential_data = crypto_service.decrypt_data(user_credential)

            # 2. 创建证明数据
            proof_data = {
                "proof_id": f"proof_{int(datetime.utcnow().timestamp())}_{hashlib.md5(str(transaction_data).encode()).hexdigest()[:8]}",
                "user_credential_id": credential_data.get("credential_id"),
                "transaction": {
                    "amount": float(transaction_data.get("amount", 0)),
                    "currency": transaction_data.get("currency", "HKD"),
                    "type": transaction_data.get("transaction_type", "transfer")
                },
                "compliance_attributes": credential_data.get("compliance_attributes", {}),
                "generated_at": datetime.utcnow().isoformat(),
                "valid": True  # 简化实现，总是有效
            }

            # 3. 生成证明（加密存储）
            zk_proof = crypto_service.encrypt_data(proof_data)

            logger.info(f"交易证明生成成功: {proof_data['proof_id']}")
            return zk_proof

        except Exception as e:
            logger.error(f"生成交易证明失败: {e}")
            raise

    def _parse_zk_proof(self, zk_proof: str) -> Dict[str, Any]:
        """解析ZK证明"""
        try:
            return crypto_service.decrypt_data(zk_proof)
        except:
            return {"valid": False}

    def _check_compliance_rules(self, amount: float, proof_data: Dict[str, Any]) -> Dict[str, Any]:
        """检查合规规则"""
        violations = []

        # 检查金额限制
        max_amount = self.compliance_rules["max_amount"]
        if amount > max_amount:
            violations.append(f"金额超过限制: {amount} > {max_amount}")

        # 检查货币类型
        currency = proof_data.get("transaction", {}).get("currency", "")
        if currency not in self.compliance_rules["allowed_currencies"]:
            violations.append(f"不支持货币: {currency}")

        # 检查KYC级别限制
        kyc_level = proof_data.get("compliance_attributes", {}).get("kyc_level", "standard")
        level_rules = self.compliance_rules["kyc_requirements"].get(kyc_level, {})

        max_single = level_rules.get("max_single", 10000.0)
        if amount > max_single:
            violations.append(f"单笔交易超过KYC级别限制: {amount} > {max_single}")

        # 确定合规等级
        compliance_level = "high"
        if violations:
            compliance_level = "low"
        elif amount > max_single * 0.8:  # 接近限制
            compliance_level = "medium"

        return {
            "overall_valid": len(violations) == 0,
            "amount_valid": amount <= max_amount,
            "currency_valid": currency in self.compliance_rules["allowed_currencies"],
            "kyc_level_valid": amount <= max_single,
            "compliance_level": compliance_level,
            "violations": violations
        }


class ZKPService:
    """ZKP服务接口"""

    def __init__(self):
        self.engine = ZKPEngine()

    async def process_kyc_verification(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理KYC验证"""
        return self.engine.generate_kyc_credential(user_data)

    async def verify_transaction(self, transaction_data: Dict[str, Any],
                                 zk_proof: str) -> Dict[str, Any]:
        """验证交易"""
        return self.engine.verify_transaction_compliance(transaction_data, zk_proof)

    async def generate_transaction_proof(self, transaction_data: Dict[str, Any],
                                         user_credential: str) -> Dict[str, Any]:
        """生成交易证明"""
        try:
            proof = self.engine.generate_transaction_proof(transaction_data, user_credential)
            return {
                "success": True,
                "proof": proof
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }