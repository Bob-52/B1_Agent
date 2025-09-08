#!/usr/bin/env python3
"""B1 Agent执行引擎主启动文件"""
import sys
import argparse
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config import get_settings
from visualization.web_interface import WebInterface


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="B1 Agent执行引擎")
    parser.add_argument("--host", default=None, help="Web服务主机地址")
    parser.add_argument("--port", type=int, default=None, help="Web服务端口")
    parser.add_argument("--config", help="配置文件路径")
    
    args = parser.parse_args()
    
    print("="*60)
    print("B1 Agent执行引擎")
    print("="*60)
    print()
    print("一个简洁但功能完整的Agent执行引擎，专注于：")
    print("• ReAct模式的核心实现")
    print("• 深度执行观测和分析")
    print("• 可视化调试界面")
    print()
    
    # 加载配置
    settings = get_settings()
    
    # 显示配置信息
    print("当前配置:")
    print(f"• 模型: Qwen-Plus ({settings.qwen_model})")
    print(f"• 调试模式: {'开启' if settings.debug else '关闭'}")
    print(f"• 日志级别: {settings.log_level}")
    print(f"• 数据目录: {settings.data_dir}")
    print(f"• API密钥: {'已配置' if settings.qwen_api_key else '未配置'}")
    
    if not settings.qwen_api_key:
        print("警告: 未设置Qwen API密钥")
        print("   请在配置文件中设置QWEN_API_KEY")
    print()
    
    # 创建并启动Web界面
    try:
        web_interface = WebInterface()
        
        print("启动Web服务...")
        web_interface.run(
            host=args.host,
            port=args.port
        )
        
    except KeyboardInterrupt:
        print("\\n服务已停止")
    except Exception as e:
        print(f"启动失败: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
