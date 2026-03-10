#!/usr/bin/env python3
"""
启动前端服务脚本
"""
import subprocess
import sys

if __name__ == "__main__":
    subprocess.run([sys.executable, "-m", "streamlit", "run", "frontend.py"])


