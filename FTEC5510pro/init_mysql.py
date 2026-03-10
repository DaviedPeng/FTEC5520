#!/usr/bin/env python3
"""
MySQL数据库初始化脚本
在运行应用前先执行此脚本创建数据库和用户
"""

import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


def create_database_and_user():
    """创建数据库和用户"""
    try:
        # 使用root用户连接（需要修改为您的root密码）
        root_password = input("请输入MySQL root密码: ")

        connection = mysql.connector.connect(
            host=os.getenv('MYSQL_HOST', 'localhost'),
            port=int(os.getenv('MYSQL_PORT', 3306)),
            user='root',
            password=root_password
        )

        if connection.is_connected():
            cursor = connection.cursor()

            # 创建数据库
            database_name = os.getenv('MYSQL_DATABASE', 'privacy_system')
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database_name}")
            print(f"✅ 数据库 {database_name} 创建成功")

            # 创建用户并授权
            username = os.getenv('MYSQL_USER', 'privacy_user')
            password = os.getenv('MYSQL_PASSWORD', 'password')

            # 检查用户是否存在
            cursor.execute("SELECT user FROM mysql.user WHERE user = %s", (username,))
            user_exists = cursor.fetchone()

            if not user_exists:
                cursor.execute(f"CREATE USER '{username}'@'%' IDENTIFIED BY '{password}'")
                print(f"✅ 用户 {username} 创建成功")

            # 授权
            cursor.execute(f"GRANT ALL PRIVILEGES ON {database_name}.* TO '{username}'@'%'")
            cursor.execute("FLUSH PRIVILEGES")
            print(f"✅ 用户 {username} 授权成功")

            # 测试新用户连接
            test_connection = mysql.connector.connect(
                host=os.getenv('MYSQL_HOST', 'localhost'),
                port=int(os.getenv('MYSQL_PORT', 3306)),
                user=username,
                password=password,
                database=database_name
            )

            if test_connection.is_connected():
                print("✅ 新用户连接测试成功")
                test_connection.close()

    except Error as e:
        print(f"❌ 数据库初始化错误: {e}")
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()
            print("✅ 数据库初始化完成")


if __name__ == "__main__":
    print("🚀 开始初始化MySQL数据库...")
    create_database_and_user()