from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text
from config import settings
import logging

logger = logging.getLogger(__name__)

# 创建SQLite异步引擎
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    future=True,
    connect_args={"check_same_thread": False}  # SQLite异步连接需要此参数
)

# 创建异步会话工厂
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)


async def get_db():
    """获取数据库会话"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """初始化数据库表"""
    from models import Base

    try:
        async with engine.begin() as conn:
            # 检查表是否存在，不存在则创建
            await conn.run_sync(Base.metadata.create_all)
            logger.info("✅ 数据库表创建/检查完成")

        # 测试连接（使用新会话）
        async with AsyncSessionLocal() as session:
            result = await session.execute(text("SELECT 1"))
            logger.info("✅ SQLite数据库连接成功")
    except Exception as e:
        logger.error(f"❌ SQLite数据库初始化失败: {e}", exc_info=True)
        raise


async def check_db_health():
    """检查数据库健康状态"""
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
            return True
    except Exception as e:
        logger.error(f"SQLite数据库健康检查失败: {e}")
        return False