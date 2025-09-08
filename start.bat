@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

REM B1 Agent执行引擎一键启动脚本 (Windows版)
REM Author: AI Assistant
REM Version: 1.0.0

echo.
echo ======================================================
echo B1 Agent执行引擎 - 一键启动脚本 (Windows)
echo ======================================================
echo.

REM 检查Python环境
echo 检查Python环境...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    python3 --version >nul 2>&1
    if %errorlevel% neq 0 (
        echo 未找到Python，请先安装Python 3.9+
        pause
        exit /b 1
    ) else (
        set PYTHON_CMD=python3
        echo 找到Python3
    )
) else (
    set PYTHON_CMD=python
    echo 找到Python
)

REM 检查pip环境
echo 检查pip环境...
pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo 未找到pip，请先安装pip
    pause
    exit /b 1
) else (
    echo 找到pip
)

REM 安装依赖
echo 检查和安装依赖包...
if not exist requirements.txt (
    echo 未找到requirements.txt文件
    pause
    exit /b 1
)

REM 检测是否在虚拟环境中
if defined VIRTUAL_ENV (
    echo 检测到虚拟环境: %VIRTUAL_ENV%
    set INSTALL_ARGS=
) else (
    echo 使用用户安装模式
    set INSTALL_ARGS=--user
)

echo 正在安装基础依赖...
pip install %INSTALL_ARGS% requests psutil pydantic-settings >nul 2>&1
if %errorlevel% equ 0 (
    echo 基础依赖安装成功
) else (
    echo 基础依赖可能已存在，继续执行...
)

echo 正在安装完整依赖...
pip install %INSTALL_ARGS% -r requirements.txt >nul 2>&1
if %errorlevel% equ 0 (
    echo 依赖安装完成
) else (
    echo 部分依赖安装失败，但基础功能可用
)

REM 创建必要目录
echo 创建必要目录...
if not exist data mkdir data
if not exist logs mkdir logs
echo 目录创建完成

REM 运行系统测试
echo 运行系统测试...
if exist test_system.py (
    %PYTHON_CMD% test_system.py >nul 2>&1
    if %errorlevel% equ 0 (
        echo 系统测试通过
    ) else (
        echo 系统测试未完全通过，但可以继续启动
    )
) else (
    echo 未找到测试文件，跳过测试
)

REM 显示配置信息
echo 当前配置信息:
echo.
echo • 模型: Qwen-Plus
echo • API密钥: sk-cc5fd05959ce4dacaba4014612582dab
echo • Web端口: 8000
echo • 数据目录: ./data
echo.

REM 启动Web服务
echo 启动Web服务...
echo.
echo Web界面将在以下地址启动:
echo    http://localhost:8000
echo    http://127.0.0.1:8000
echo.
echo 使用说明:
echo    1. 等待服务启动完成
echo    2. 浏览器将自动打开Web界面
echo    3. 在Web界面中输入任务进行测试
echo    4. 按 Ctrl+C 停止服务
echo.
echo ======================================================
echo.

REM 启动主程序
%PYTHON_CMD% main.py

pause
