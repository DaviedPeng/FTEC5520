#!/usr/bin/env python3
"""
测试数据库连接和表创建
"""
import asyncio
from database import init_db, check_db_health, AsyncSessionLocal
from models import User
from sqlalchemy import select

async def test_database():
    """测试数据库功能"""
    print("🔍 测试数据库连接...")
    
    try:
        # 初始化数据库
        await init_db()
        print("✅ 数据库初始化成功")
        
        # 检查健康状态
        is_healthy = await check_db_health()
        if is_healthy:
            print("✅ 数据库健康检查通过")
        else:
            print("❌ 数据库健康检查失败")
            return
        
        # 测试查询
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(User))
            users = result.scalars().all()
            print(f"✅ 数据库查询成功，当前用户数: {len(users)}")
        
        print("✅ 所有测试通过！")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_database())


