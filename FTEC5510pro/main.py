from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import uvicorn
import logging
from datetime import datetime

from config import settings
from database import init_db, check_db_health
from api import users, transactions, audit

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("🚀 启动隐私合规交易系统...")

    try:
        await init_db()
        logger.info("✅ 数据库初始化完成")
    except Exception as e:
        logger.error(f"❌ 数据库初始化失败: {e}")
        raise

    yield

    logger.info("🔄 应用关闭中...")


app = FastAPI(
    title=settings.app_name,
    description="基于ZKP的隐私合规交易平台 - 简化版本",
    version=settings.version,
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None
)

# CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(users.router, prefix="/api/v1/users", tags=["用户管理"])
app.include_router(transactions.router, prefix="/api/v1/transactions", tags=["交易管理"])
app.include_router(audit.router, prefix="/api/v1/audit", tags=["监管审计"])


@app.get("/")
async def root():
    return {
        "message": settings.app_name,
        "version": settings.version,
        "description": "隐私合规交易系统API",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/health")
async def health_check():
    db_healthy = await check_db_health()

    status = "healthy" if db_healthy else "unhealthy"
    status_code = 200 if db_healthy else 503

    return JSONResponse(
        status_code=status_code,
        content={
            "status": status,
            "database": "connected" if db_healthy else "disconnected",
            "timestamp": datetime.utcnow().isoformat()
        }
    )


@app.get("/api/v1/zkp/compliance-rules")
async def get_compliance_rules():
    """获取合规规则"""
    from services.zkp_engine import ZKPEngine
    engine = ZKPEngine()
    return {
        "compliance_rules": engine.compliance_rules,
        "last_updated": datetime.utcnow().isoformat()
    }




if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info",
        # ----------------------------------------------------
        # 在这里添加下面这行代码来解决问题
        # ----------------------------------------------------
        reload_excludes=["*.db", "*.sqlite", "*.sqlite3", "*.log"]
    )