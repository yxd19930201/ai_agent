@echo off
REM 智能测试框架 Web 界面启动脚本

echo.
echo 欢迎使用智能测试框架 Web 界面
echo ================================
echo.

REM 设置环境变量
set AI_PROVIDER=deepseek

REM 启动Flask应用
echo 正在启动Web服务器...
echo 访问 http://localhost:5001 以使用界面
echo 按 Ctrl+C 停止服务器
echo.

python web_app.py

pause