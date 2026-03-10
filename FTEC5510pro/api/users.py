from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
from typing import Optional
import logging

from database import get_db
from auth import get_current_user, authenticate_user, create_access_token, get_password_hash
from models import User, KYCData
from services.zkp_engine import ZKPService
from services.crypto_service import crypto_service

router = APIRouter()
logger = logging.getLogger(__name__)


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    username: str
    password: str


class KYCSubmit(BaseModel):
    full_name: str
    id_number: str
    country: str
    risk_level: str = "medium"
    kyc_level: str = "standard"


class Token(BaseModel):
    access_token: str
    token_type: str
    user: dict


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    """用户注册"""
    try:
        # 检查用户是否存在
        logger.info(f"开始注册流程 - 用户名: {user_data.username}, 邮箱: {user_data.email}")
        
        result = await db.execute(select(User).where(User.username == user_data.username))
        existing_user = result.scalar_one_or_none()
        if existing_user:
            logger.warning(f"注册失败：用户名已存在 - {user_data.username}")
            raise HTTPException(status_code=400, detail="用户名已存在")

        result = await db.execute(select(User).where(User.email == user_data.email))
        existing_email = result.scalar_one_or_none()
        if existing_email:
            logger.warning(f"注册失败：邮箱已存在 - {user_data.email}")
            raise HTTPException(status_code=400, detail="邮箱已存在")

        # 验证密码长度（添加日志以便调试）
        password_bytes = user_data.password.encode('utf-8')
        password_length = len(password_bytes)
        logger.info(f"注册请求 - 用户名: {user_data.username}, 密码长度: {password_length} 字节")
        
        if password_length > 72:
            logger.warning(f"密码长度超过限制: {password_length} 字节")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="密码长度不能超过72字节（约72个字符），请使用更短的密码"
            )
        
        # 创建用户
        try:
            logger.debug(f"开始生成密码哈希，密码长度: {password_length} 字节")
            hashed_password = get_password_hash(user_data.password)
            logger.debug("密码哈希生成成功")
            
            user = User(
                username=user_data.username,
                email=user_data.email,
                hashed_password=hashed_password
            )
        except ValueError as e:
            # ValueError 可能是密码长度问题或其他验证问题
            error_msg = str(e)
            logger.warning(f"密码哈希 ValueError: {error_msg}")
            
            # 只对明确的密码长度错误进行特殊处理
            if ("72字节" in error_msg or "72 bytes" in error_msg) and ("不能超过" in error_msg or "cannot be longer" in error_msg.lower()):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="密码长度不能超过72字节（约72个字符），请使用更短的密码"
                )
            # 其他 ValueError 按原错误信息返回
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"密码验证失败: {error_msg}"
            )
        except RuntimeError as e:
            # RuntimeError 通常是密码哈希失败
            error_msg = str(e)
            logger.error(f"密码哈希 RuntimeError: {error_msg}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"密码处理失败: {error_msg}"
            )
        except Exception as e:
            # 捕获其他可能的异常
            error_msg = str(e)
            error_type = type(e).__name__
            logger.error(f"密码哈希异常 ({error_type}): {error_msg}", exc_info=True)
            
            # 只对明确的密码长度错误进行转换
            if ("72 bytes" in error_msg.lower() and "cannot be longer" in error_msg.lower()):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="密码长度不能超过72字节（约72个字符），请使用更短的密码"
                )
            # 其他异常按原样抛出
            raise

        db.add(user)
        await db.commit()
        await db.refresh(user)

        logger.info(f"用户注册成功: {user.username}")
        return {"message": "用户注册成功", "user_id": user.id}
    
    except HTTPException as e:
        # 重新抛出HTTP异常（保留原始状态码和详情）
        logger.warning(f"注册请求被拒绝: {e.status_code} - {e.detail}")
        raise
    except Exception as e:
        # 记录详细的错误信息
        logger.error(f"用户注册失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"注册失败: {str(e)}"
        )


@router.post("/login", response_model=Token)
async def login(login_data: UserLogin, db: AsyncSession = Depends(get_db)):
    """用户登录"""
    user = await authenticate_user(db, login_data.username, login_data.password)
    if not user:
        raise HTTPException(status_code=400, detail="用户名或密码错误")

    access_token = create_access_token(data={"sub": user.username})

    user_data = {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "kyc_status": user.kyc_status
    }

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user_data
    }


@router.post("/kyc")
async def submit_kyc(
        kyc_data: KYCSubmit,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
):
    """提交KYC信息"""
    # 检查是否已提交KYC
    result = await db.execute(select(KYCData).where(KYCData.user_id == current_user.id))
    existing_kyc = result.scalar_one_or_none()

    if existing_kyc:
        raise HTTPException(status_code=400, detail="KYC信息已提交")

    # 处理KYC数据
    zkp_service = ZKPService()

    try:
        # 生成匿名凭证
        user_kyc_data = kyc_data.dict()
        user_kyc_data["user_id"] = current_user.id
        user_kyc_data["submission_date"] = str(current_user.created_at)

        credential, data_hash = zkp_service.engine.generate_kyc_credential(user_kyc_data)

        # 保存KYC数据（加密）
        encrypted_kyc = crypto_service.encrypt_data(user_kyc_data)

        kyc_record = KYCData(
            user_id=current_user.id,
            encrypted_data=encrypted_kyc,
            data_hash=data_hash,
            country_code=kyc_data.country,
            risk_level=kyc_data.risk_level,
            kyc_level=kyc_data.kyc_level,
            is_verified=True  # 简化实现，自动验证
        )

        # 更新用户凭证
        current_user.anonymous_credential = credential
        current_user.credential_hash = data_hash
        current_user.kyc_status = "verified"

        db.add(kyc_record)
        await db.commit()

        logger.info(f"用户KYC提交成功: {current_user.username}")

        return {
            "message": "KYC提交成功",
            "kyc_status": "verified",
            "credential_generated": True
        }

    except Exception as e:
        logger.error(f"KYC提交失败: {e}")
        raise HTTPException(status_code=500, detail="KYC处理失败")


@router.get("/profile")
async def get_profile(current_user: User = Depends(get_current_user)):
    """获取用户资料"""
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "kyc_status": current_user.kyc_status,
        "created_at": current_user.created_at
    }