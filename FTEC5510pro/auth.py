from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import bcrypt

from config import settings
from database import get_db
from models import User

# 密码加密
# 尝试使用 passlib，如果失败则回退到直接使用 bcrypt
try:
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    # 测试 passlib 是否正常工作
    _ = pwd_context.hash("test")
    USE_PASSLIB = True
except Exception as e:
    import logging
    logger = logging.getLogger(__name__)
    logger.warning(f"passlib/bcrypt 初始化失败，将使用直接 bcrypt: {e}")
    USE_PASSLIB = False
    pwd_context = None

security = HTTPBearer()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    if USE_PASSLIB and pwd_context:
        return pwd_context.verify(plain_password, hashed_password)
    else:
        # 直接使用 bcrypt
        password_bytes = plain_password.encode('utf-8')
        hashed_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(password_bytes, hashed_bytes)


def get_password_hash(password: str) -> str:
    """
    生成密码哈希
    
    Args:
        password: 明文密码（最多72字节）
    
    Returns:
        哈希后的密码
    
    Raises:
        ValueError: 如果密码超过72字节
    """
    import logging
    logger = logging.getLogger(__name__)
    
    # bcrypt限制：密码最多72字节
    # 需要确保密码在传递给 passlib 之前不超过72字节
    password_bytes = password.encode('utf-8')
    password_length = len(password_bytes)
    
    if password_length > 72:
        raise ValueError("密码长度不能超过72字节（约72个字符）")
    
    try:
        logger.debug(f"开始哈希密码，长度: {password_length} 字节")
        
        # 优先使用 passlib，如果不可用则直接使用 bcrypt
        if USE_PASSLIB and pwd_context:
            try:
                hashed = pwd_context.hash(password)
                logger.debug("密码哈希成功 (使用 passlib)")
                return hashed
            except Exception as passlib_error:
                error_msg = str(passlib_error).lower()
                # 如果是 bcrypt 版本兼容性问题，回退到直接使用 bcrypt
                if "72 bytes" in error_msg or "cannot be longer" in error_msg:
                    logger.warning(f"passlib 失败，回退到直接 bcrypt: {passlib_error}")
                    # 继续使用直接 bcrypt
                else:
                    raise
        
        # 直接使用 bcrypt 库
        password_bytes = password.encode('utf-8')
        salt = bcrypt.gensalt()
        hashed_bytes = bcrypt.hashpw(password_bytes, salt)
        hashed = hashed_bytes.decode('utf-8')
        logger.debug("密码哈希成功 (使用直接 bcrypt)")
        return hashed
        
    except Exception as e:
        # 如果所有方法都失败，抛出错误
        error_msg = str(e)
        error_type = type(e).__name__
        logger.error(f"密码哈希失败 ({error_type}): {error_msg}")
        raise RuntimeError(f"密码哈希失败: {error_msg}") from e


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)

    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


async def get_current_user(
        credentials: HTTPAuthorizationCredentials = Depends(security),
        db: AsyncSession = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(credentials.credentials, settings.secret_key, algorithms=[settings.algorithm])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()

    if user is None or not user.is_active:
        raise credentials_exception

    return user


async def authenticate_user(db: AsyncSession, username: str, password: str) -> Optional[User]:
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(password, user.hashed_password):
        return None

    return user