from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional
import json
import logging

from database import get_db
from auth import get_current_user
from models import User, Transaction
from services.zkp_engine import ZKPService
from services.crypto_service import crypto_service

router = APIRouter()
logger = logging.getLogger(__name__)


class TransactionRequest(BaseModel):
    amount: float = Field(..., gt=0, description="交易金额")
    currency: str = Field(default="HKD", description="货币类型")
    recipient: str = Field(..., description="接收方标识")
    transaction_type: str = Field(..., description="交易类型")


class TransactionResponse(BaseModel):
    transaction_id: str
    transaction_hash: str
    status: str
    zk_proof: str
    public_output: dict
    timestamp: datetime


@router.post("/create", response_model=TransactionResponse)
async def create_transaction(
        request: TransactionRequest,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
):
    """创建隐私保护交易"""
    try:
        # 验证用户凭证
        if not current_user.anonymous_credential:
            raise HTTPException(status_code=400, detail="请先完成KYC认证")

        zkp_service = ZKPService()

        # 准备交易数据
        transaction_data = {
            "amount": request.amount,
            "currency": request.currency,
            "recipient": request.recipient,
            "transaction_type": request.transaction_type,
            "timestamp": datetime.utcnow().isoformat(),
            "user_id": current_user.id
        }

        # 生成ZK证明
        proof_result = await zkp_service.generate_transaction_proof(
            transaction_data,
            current_user.anonymous_credential
        )

        if not proof_result["success"]:
            raise HTTPException(status_code=400, detail=f"证明生成失败: {proof_result.get('error')}")

        # 验证交易合规性
        verification_result = await zkp_service.verify_transaction(
            transaction_data,
            proof_result["proof"]
        )

        if not verification_result["compliant"]:
            raise HTTPException(
                status_code=400,
                detail=f"交易不合规: {verification_result.get('reason', '未知原因')}"
            )

        # 生成交易哈希
        tx_hash = crypto_service.generate_transaction_hash(transaction_data)

        # 创建交易记录
        transaction = Transaction(
            user_id=current_user.id,
            transaction_hash=tx_hash,
            zk_proof=proof_result["proof"],
            public_output=json.dumps(verification_result["public_output"]),
            amount=request.amount,
            currency=request.currency,
            transaction_type=request.transaction_type,
            status="completed",
            completed_at=datetime.utcnow(),
            block_hash=f"block_{int(datetime.utcnow().timestamp())}"  # 模拟区块哈希
        )

        db.add(transaction)
        await db.commit()
        await db.refresh(transaction)

        logger.info(f"交易创建成功: {transaction.id}")

        return TransactionResponse(
            transaction_id=transaction.id,
            transaction_hash=transaction.transaction_hash,
            status=transaction.status,
            zk_proof=transaction.zk_proof,
            public_output=json.loads(transaction.public_output),
            timestamp=transaction.created_at
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"交易创建失败: {e}")
        raise HTTPException(status_code=500, detail="交易创建失败")


@router.get("/{transaction_hash}")
async def get_transaction(
        transaction_hash: str,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
):
    """获取交易信息"""
    result = await db.execute(
        select(Transaction).where(
            Transaction.transaction_hash == transaction_hash,
            Transaction.user_id == current_user.id
        )
    )
    transaction = result.scalar_one_or_none()

    if not transaction:
        raise HTTPException(status_code=404, detail="交易未找到")

    return {
        "transaction_hash": transaction.transaction_hash,
        "status": transaction.status,
        "public_output": json.loads(transaction.public_output),
        "transaction_type": transaction.transaction_type,
        "timestamp": transaction.created_at,
        "block_hash": transaction.block_hash  # 模拟区块链信息
    }


@router.get("/user/history")
async def get_user_transactions(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
        page: int = Query(1, ge=1),
        limit: int = Query(20, ge=1, le=100)
):
    """获取用户交易历史"""
    offset = (page - 1) * limit

    # 查询交易
    result = await db.execute(
        select(Transaction)
        .where(Transaction.user_id == current_user.id)
        .order_by(Transaction.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    transactions = result.scalars().all()

    # 查询总数
    count_result = await db.execute(
        select(func.count(Transaction.id)).where(Transaction.user_id == current_user.id)
    )
    total = count_result.scalar()

    return {
        "transactions": [
            {
                "transaction_hash": tx.transaction_hash,
                "type": tx.transaction_type,
                "status": tx.status,
                "amount": tx.amount,
                "currency": tx.currency,
                "timestamp": tx.created_at,
                "public_output": json.loads(tx.public_output)
            }
            for tx in transactions
        ],
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit
        }
    }