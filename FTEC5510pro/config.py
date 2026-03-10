from pydantic_settings import BaseSettings
from typing import List
from pydantic import Field


class Settings(BaseSettings):
    """应用配置"""

    # 应用配置
    app_name: str = Field(default="隐私合规交易系统")
    version: str = Field(default="1.0.0")
    debug: bool = Field(default=True)
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)

    # SQLite数据库配置
    sqlite_database: str = Field(default="privacy_system.db")

    @property
    def database_url(self) -> str:
        """构建SQLite数据库连接URL"""
        return f"sqlite+aiosqlite:///./{self.sqlite_database}"

    # 安全配置
    secret_key: str = Field(default="your-super-secret-key-change-in-production")
    algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=30)

    # ZKP配置
    zkp_circuits_path: str = Field(default="./circuits")

    # 交易限制
    max_transaction_amount: float = Field(default=1000000.0)

    # CORS配置
    allowed_origins: List[str] = Field(default=["http://localhost:3000", "http://localhost:8501"])

    class Config:
        env_file = ".env"


settings = Settings()