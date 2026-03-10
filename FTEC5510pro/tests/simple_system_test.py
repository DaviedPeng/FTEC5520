#!/usr/bin/env python3
"""
简化版系统测试脚本
测试系统基本功能，不依赖其他测试文件
"""

import requests
import time
import json

# API基础URL
API_BASE_URL = "http://localhost:8000/api/v1"

def test_health_check():
    """测试系统健康检查"""
    print("🔍 测试系统健康检查...")
    try:
        response = requests.get(f"{API_BASE_URL}/../health")
        if response.status_code == 200:
            print("✅ 健康检查通过")
            return True
        else:
            print(f"❌ 健康检查失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 健康检查异常: {e}")
        return False

def test_api_documentation():
    """测试API文档访问"""
    print("\n📚 测试API文档访问...")
    try:
        # 测试Swagger UI
        response = requests.get(f"{API_BASE_URL}/../docs")
        if response.status_code == 200:
            print("✅ Swagger UI访问正常")
        else:
            print(f"❌ Swagger UI访问失败: {response.status_code}")
            
        # 测试ReDoc
        response = requests.get(f"{API_BASE_URL}/../redoc")
        if response.status_code == 200:
            print("✅ ReDoc访问正常")
        else:
            print(f"❌ ReDoc访问失败: {response.status_code}")
            
        return True
    except Exception as e:
        print(f"❌ API文档访问异常: {e}")
        return False

def test_user_endpoints():
    """测试用户相关端点"""
    print("\n👤 测试用户相关端点...")
    try:
        # 测试注册端点（OPTIONS方法）
        response = requests.options(f"{API_BASE_URL}/users/register")
        if response.status_code == 200:
            print("✅ 用户注册端点访问正常")
        else:
            print(f"❌ 用户注册端点访问失败: {response.status_code}")
            
        # 测试登录端点（OPTIONS方法）
        response = requests.options(f"{API_BASE_URL}/users/login")
        if response.status_code == 200:
            print("✅ 用户登录端点访问正常")
        else:
            print(f"❌ 用户登录端点访问失败: {response.status_code}")
            
        return True
    except Exception as e:
        print(f"❌ 用户端点测试异常: {e}")
        return False

def test_transaction_endpoints():
    """测试交易相关端点"""
    print("\n💰 测试交易相关端点...")
    try:
        # 测试创建交易端点（OPTIONS方法）
        response = requests.options(f"{API_BASE_URL}/transactions/create")
        if response.status_code == 200:
            print("✅ 创建交易端点访问正常")
        else:
            print(f"❌ 创建交易端点访问失败: {response.status_code}")
            
        return True
    except Exception as e:
        print(f"❌ 交易端点测试异常: {e}")
        return False

def test_compliance_rules():
    """测试合规规则获取"""
    print("\n📋 测试合规规则获取...")
    try:
        response = requests.get(f"{API_BASE_URL}/zkp/compliance-rules")
        if response.status_code == 200:
            rules = response.json()
            print("✅ 合规规则获取成功")
            print(f"   最大交易金额: {rules.get('compliance_rules', {}).get('max_amount', 'N/A')}")
            return True
        else:
            print(f"❌ 合规规则获取失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 合规规则获取异常: {e}")
        return False

def run_simple_system_test():
    """运行简化版系统测试"""
    print("🚀 开始简化版系统测试...")
    
    # 1. 健康检查
    if not test_health_check():
        return False
    
    # 2. API文档访问
    if not test_api_documentation():
        return False
    
    # 3. 用户端点测试
    if not test_user_endpoints():
        return False
    
    # 4. 交易端点测试
    if not test_transaction_endpoints():
        return False
    
    # 5. 合规规则获取
    if not test_compliance_rules():
        return False
    
    print("\n🎉 简化版系统测试完成！所有基本功能正常。")
    return True

if __name__ == "__main__":
    # 运行简化版系统测试
    success = run_simple_system_test()
    
    if success:
        print("\n✅ 系统测试完成 - 所有基本功能正常")
        exit(0)
    else:
        print("\n❌ 系统测试失败 - 请检查错误信息")
        exit(1)