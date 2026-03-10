import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from database import engine, init_db
from models import User, KYCData, Transaction
from auth import get_password_hash
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
import json


async def create_test_data():
    """创建测试数据"""
    await init_db()

    async with AsyncSession(engine) as session:
        # 创建测试用户
        test_users = [
            User(
                username="test_user_1",
                email="user1@test.com",
                hashed_password=get_password_hash("password123"),
                kyc_status="verified"
            ),
            User(
                username="test_user_2",
                email="user2@test.com",
                hashed_password=get_password_hash("password123"),
                kyc_status="verified"
            ),
            User(
                username="regulator_hkma",
                email="regulator@hkma.gov.hk",
                hashed_password=get_password_hash("regulator123"),
                kyc_status="verified"
            )
        ]

        for user in test_users:
            session.add(user)

        await session.commit()
        await session.refresh(test_users[0])  # 刷新获取ID

        # 为前两个用户创建KYC数据
        from services.crypto_service import crypto_service
        from services.zkp_engine import ZKPEngine

        zkp_engine = ZKPEngine()

        for i, user in enumerate(test_users[:2], 1):
            kyc_data = {
                "full_name": f"Test User {i}",
                "id_number": f"ID12345678{i}",
                "country": "HK",
                "risk_level": "low",
                "kyc_level": "standard"
            }

            credential, data_hash = zkp_engine.generate_kyc_credential(kyc_data)

            kyc_record = KYCData(
                user_id=user.id,
                encrypted_data=crypto_service.encrypt_data(kyc_data),
                data_hash=data_hash,
                country_code="HK",
                risk_level="low",
                kyc_level="standard",
                is_verified=True,
                verified_at=datetime.utcnow()
            )

            user.anonymous_credential = credential
            user.credential_hash = data_hash

            session.add(kyc_record)

        # 创建一些测试交易记录
        for i, user in enumerate(test_users[:2], 1):
            for j in range(3):  # 每个用户创建3条测试交易
                transaction = Transaction(
                    user_id=user.id,
                    transaction_hash=f"tx_test_{user.id[:8]}_{j}",
                    zk_proof="test_zk_proof_data",
                    public_output=json.dumps({
                        "amount_compliant": True,
                        "currency_compliant": True,
                        "max_allowed_amount": 1000000,
                        "actual_amount": 1000 * (j + 1),
                        "compliance_level": "high"
                    }),
                    amount=1000 * (j + 1),
                    currency="HKD",
                    transaction_type="transfer",
                    status="completed",
                    completed_at=datetime.utcnow(),
                    block_hash=f"block_test_{i}_{j}"
                )
                session.add(transaction)

        await session.commit()

        print("✅ MySQL测试数据创建完成")
        print("测试用户:")
        print("  test_user_1 / password123")
        print("  test_user_2 / password123")
        print("监管用户:")
        print("  regulator_hkma / regulator123")
        print("\n访问地址: http://localhost:8000/docs")


if __name__ == "__main__":
    asyncio.run(create_test_data())