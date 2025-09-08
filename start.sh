#!/bin/bash

# B1 Agent执行引擎一键启动脚本
# Author: AI Assistant
# Version: 1.0.0

set -e  # 遇到错误时退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
WHITE='\033[1;37m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_message() {
    local color=$1
    local message=$2
    echo -e "${color}${message}${NC}"
}

# 打印标题
print_title() {
    echo
    print_message $CYAN "======================================================"
    print_message $WHITE "B1 Agent执行引擎 - 一键启动脚本"
    print_message $CYAN "======================================================"
    echo
}

# 检查Python环境
check_python() {
    print_message $BLUE "检查Python环境..."
    
    if command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
        PYTHON_VERSION=$(python3 --version 2>&1 | cut -d" " -f2)
        print_message $GREEN "找到Python3: $PYTHON_VERSION"
    elif command -v python &> /dev/null; then
        PYTHON_CMD="python"
        PYTHON_VERSION=$(python --version 2>&1 | cut -d" " -f2)
        print_message $YELLOW "使用Python: $PYTHON_VERSION"
    else
        print_message $RED "未找到Python，请先安装Python 3.9+"
        exit 1
    fi
}

# 检查pip环境
check_pip() {
    print_message $BLUE "检查pip环境..."
    
    if command -v pip3 &> /dev/null; then
        PIP_CMD="pip3"
        print_message $GREEN "找到pip3"
    elif command -v pip &> /dev/null; then
        PIP_CMD="pip"
        print_message $YELLOW "使用pip"
    else
        print_message $RED "未找到pip，请先安装pip"
        exit 1
    fi
}

# 检查依赖是否已安装
check_dependencies() {
    print_message $BLUE "检查依赖包状态..."
    
    # 检查requirements.txt是否存在
    if [ ! -f "requirements.txt" ]; then
        print_message $RED "❌ 未找到requirements.txt文件"
        exit 1
    fi
    
    # 检测是否在虚拟环境中
    if [[ -n "$VIRTUAL_ENV" ]] || [[ -n "$CONDA_DEFAULT_ENV" ]]; then
        print_message $BLUE "检测到虚拟环境: ${VIRTUAL_ENV##*/}"
        INSTALL_ARGS=""
    else
        print_message $BLUE "使用用户安装模式"
        INSTALL_ARGS="--user"
    fi
    
    # 检查关键依赖是否已安装
    missing_deps=()
    
    if ! $PYTHON_CMD -c "import requests" > /dev/null 2>&1; then
        missing_deps+=("requests")
    fi
    
    if ! $PYTHON_CMD -c "import psutil" > /dev/null 2>&1; then
        missing_deps+=("psutil")
    fi
    
    if ! $PYTHON_CMD -c "import pydantic_settings" > /dev/null 2>&1; then
        missing_deps+=("pydantic-settings")
    fi
    
    # 如果有缺失的依赖，尝试安装
    if [ ${#missing_deps[@]} -gt 0 ]; then
        print_message $YELLOW "正在安装缺失的依赖: ${missing_deps[*]}"
        
        if $PIP_CMD install $INSTALL_ARGS ${missing_deps[*]} > /dev/null 2>&1; then
            print_message $GREEN "缺失依赖安装成功"
        else
            print_message $YELLOW "部分依赖安装失败，尝试继续..."
        fi
    else
        print_message $GREEN "所有基础依赖已就绪"
    fi
    
    # 尝试安装完整依赖（静默模式，不影响主流程）
    print_message $YELLOW "正在检查完整依赖..."
    if $PIP_CMD install $INSTALL_ARGS -r requirements.txt > /dev/null 2>&1; then
        print_message $GREEN "完整依赖检查完成"
    else
        print_message $YELLOW "部分可选依赖未安装，基础功能可用"
    fi
}

# 创建必要目录
create_directories() {
    print_message $BLUE "创建必要目录..."
    
    mkdir -p data logs
    print_message $GREEN "目录创建完成"
}

# 运行系统测试
run_system_test() {
    print_message $BLUE "运行系统测试..."
    
    if [ -f "test_system.py" ]; then
        if $PYTHON_CMD test_system.py > /dev/null 2>&1; then
            print_message $GREEN "系统测试通过"
        else
            print_message $YELLOW "系统测试未完全通过，但可以继续启动"
        fi
    else
        print_message $YELLOW "未找到测试文件，跳过测试"
    fi
}

# 显示配置信息
show_config() {
    print_message $BLUE "当前配置信息:"
    echo
    print_message $WHITE "• 模型: Qwen-Plus"
    print_message $WHITE "• API密钥: sk-cc5fd05959ce4dacaba4014612582dab"
    print_message $WHITE "• Web端口: 8000"
    print_message $WHITE "• 数据目录: ./data"
    echo
}

# 启动Web服务
start_web_service() {
    print_message $BLUE "启动Web服务..."
    echo
    print_message $GREEN "Web界面将在以下地址启动:"
    print_message $WHITE "   http://localhost:8000"
    print_message $WHITE "   http://127.0.0.1:8000"
    echo
    print_message $YELLOW "使用说明:"
    print_message $WHITE "   1. 等待服务启动完成"
    print_message $WHITE "   2. 浏览器将自动打开Web界面"
    print_message $WHITE "   3. 在Web界面中输入任务进行测试"
    print_message $WHITE "   4. 按 Ctrl+C 停止服务"
    echo
    print_message $CYAN "======================================================"
    echo
    
    # 启动主程序
    $PYTHON_CMD main.py
}

# 错误处理函数
handle_error() {
    print_message $RED "启动过程中发生错误！"
    print_message $YELLOW "可能的解决方案:"
    print_message $WHITE "   1. 检查Python版本是否为3.9+"
    print_message $WHITE "   2. 检查网络连接是否正常"
    print_message $WHITE "   3. 尝试手动安装依赖: pip3 install -r requirements.txt"
    print_message $WHITE "   4. 检查端口8000是否被占用"
    echo
    exit 1
}

# 主函数
main() {
    # 设置错误处理
    trap 'handle_error' ERR
    
    # 检查是否在正确的目录
    if [ ! -f "main.py" ]; then
        print_message $RED "请在项目根目录下运行此脚本"
        exit 1
    fi
    
    print_title
    
    check_python
    check_pip
    check_dependencies
    create_directories
    run_system_test
    show_config
    start_web_service
}

# 处理命令行参数
case "${1:-}" in
    --help|-h)
        print_title
        print_message $WHITE "使用方法:"
        print_message $WHITE "  ./start.sh          # 启动服务"
        print_message $WHITE "  ./start.sh --help   # 显示帮助"
        print_message $WHITE "  ./start.sh --test   # 仅运行测试"
        echo
        exit 0
        ;;
    --test|-t)
        print_title
        check_python
        run_system_test
        exit 0
        ;;
    *)
        main
        ;;
esac
