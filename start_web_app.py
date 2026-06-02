#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
智能测试框架 Web 前端启动器
"""

import os
import webbrowser
import time
from threading import Timer
import subprocess
import sys
from pathlib import Path

def start_server():
    """启动Web服务器"""
    os.environ['AI_PROVIDER'] = 'deepseek'

    # 确保在正确的目录中
    project_root = Path(__file__).parent
    os.chdir(project_root)

    # 启动Flask应用
    os.system("python web_app.py")

if __name__ == "__main__":
    print("智能测试框架 Web 前端启动器")
    print("="*40)
    print("正在启动Web服务器...")
    print("服务器将在 http://localhost:5001 上运行")
    print("\n如果浏览器没有自动打开，请手动访问 http://localhost:5001")
    print("\n按 Ctrl+C 停止服务器")
    print()

    start_server()