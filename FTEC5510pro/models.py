from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, Float, ForeignKey
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

Base = declarative_base()


def generate_uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    # MySQL适配：使用String(36)存储UUID
    id = Column(String(36), primary_key=True, default=generate_uuid)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # KYC状态
    kyc_status = Column(String(20), default="pending")  # pending, verified, rejected

    # 匿名凭证
    anonymous_credential = Column(Text)  # MySQL的TEXT类型
    credential_hash = Column(String(255), unique=True)

    # 关系
    transactions = relationship("Transaction", back_populates="user")
    kyc_data = relationship("KYCData", back_populates="user", uselist=False)


class KYCData(Base):
    __tablename__ = "kyc_data"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, unique=True)

    # 加密的KYC信息
    encrypted_data = Column(Text, nullable=False)  # MySQL的TEXT类型
    data_hash = Column(String(255), unique=True, nullable=False)

    # 可验证的属性
    country_code = Column(String(3))
    risk_level = Column(String(10), default="medium")  # low, medium, high
    kyc_level = Column(String(20), default="standard")
    is_verified = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)
    verified_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="kyc_data")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)

    # 隐私保护交易数据
    transaction_hash = Column(String(255), unique=True, nullable=False, index=True)
    zk_proof = Column(Text, nullable=False)  # MySQL的TEXT类型
    public_output = Column(Text)  # JSON字符串存储公开输出

    # 交易元数据
    amount = Column(Float)  # MySQL的FLOAT类型
    currency = Column(String(10), default="HKD")
    transaction_type = Column(String(20))  # transfer, exchange, cross_border
    status = Column(String(20), default="pending")

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    # 模拟区块链特性
    block_hash = Column(String(255))  # 模拟区块哈希
    previous_hash = Column(String(255))  # 模拟区块链链接

    user = relationship("User", back_populates="transactions")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    regulator_id = Column(String(100), nullable=False)
    transaction_hash = Column(String(255), nullable=False, index=True)
    access_reason = Column(Text, nullable=False)  # MySQL的TEXT类型
    accessed_at = Column(DateTime, default=datetime.utcnow)
    decrypted_data = Column(Text)  # 加密存储的解密数据
    access_granted = Column(Boolean, default=True)