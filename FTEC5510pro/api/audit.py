from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from datetime import datetime
import logging
import json

from database import get_db
from models import Transaction, AuditLog
from services.crypto_service import crypto_service

router = APIRouter()
logger = logging.getLogger(__name__)


class AuditRequest(BaseModel):
    transaction_hash: str
    reason: str
    regulator_id: str


@router.post("/access")
async def regulator_audit(
        request: AuditRequest,
        db: AsyncSession = Depends(get_db)
):
    """监管审计访问"""
    try:
        # 验证监管身份（简化实现）
        if not request.regulator_id.startswith("regulator_"):
            raise HTTPException(status_code=403, detail="无权限访问")

        # 查询交易
        result = await db.execute(
            select(Transaction).where(Transaction.transaction_hash == request.transaction_hash)
        )
        transaction = result.scalar_one_or_none()

        if not transaction:
            raise HTTPException(status_code=404, detail="交易未找到")

        # 解密交易数据（模拟选择性披露）
        decrypted_data = {
            "transaction_id": transaction.id,
            "user_id": transaction.user_id[:8] + "...",  # 部分隐藏
            "amount": transaction.amount,
            "currency": transaction.currency,
            "type": transaction.transaction_type,
            "timestamp": transaction.created_at.isoformat(),
            "compliance_data": json.loads(transaction.public_output)
        }

        # 为监管机构加密数据
        encrypted_for_regulator = crypto_service.encrypt_for_regulator(decrypted_data)

        # 记录审计日志
        audit_log = AuditLog(
            regulator_id=request.regulator_id,
            transaction_hash=request.transaction_hash,
            access_reason=request.reason,
            decrypted_data=encrypted_for_regulator
        )

        db.add(audit_log)
        await db.commit()

        logger.info(f"监管审计访问: {request.regulator_id} -> {request.transaction_hash}")

        return {
            "access_granted": True,
            "transaction_data": encrypted_for_regulator,  # 加密数据
            "audit_log_id": audit_log.id,
            "accessed_at": audit_log.accessed_at
        }

    except Exception as e:
        logger.error(f"监管审计失败: {e}")
        raise HTTPException(status_code=500, detail="审计访问失败")


@router.get("/decrypt")
async def decrypt_audit_data(
        encrypted_data: str,
        regulator_id: str
):
    """监管机构解密数据（模拟监管节点）"""
    try:
        # 验证监管身份
        if not regulator_id.startswith("regulator_"):
            raise HTTPException(status_code=403, detail="无权限解密")

        # 解密数据
        decrypted_data = crypto_service.regulator_decrypt(encrypted_data)

        return {
            "decrypted_successfully": True,
            "data": decrypted_data
        }

    except Exception as e:
        logger.error(f"数据解密失败: {e}")
        return {
            "decrypted_successfully": False,
            "error": str(e)
        }