#!/usr/bin/env python3
"""简单的系统测试脚本"""
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_imports():
    """测试模块导入"""
    print("测试模块导入...")
    
    try:
        from config.settings import get_settings
        print("配置模块导入成功")
        
        from core.models import ExecutionStep, ExecutionTrace, ToolCall
        print("核心模型导入成功")
        
        from tools.base_tool import BaseTool, ToolResult
        from tools.calculator import Calculator
        from tools.search_tool import SearchTool
        from tools.file_tool import FileTool
        print("工具模块导入成功")
        
        from core.tool_manager import ToolManager
        print("工具管理器导入成功")
        
        from core.memory import Memory
        print("记忆模块导入成功")
        
        return True
        
    except Exception as e:
        print(f"导入失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_tool_manager():
    """测试工具管理器"""
    print("\\n测试工具管理器...")
    
    try:
        from core.tool_manager import ToolManager
        
        # 创建工具管理器
        tm = ToolManager()
        
        # 测试获取可用工具
        tools = tm.get_available_tools()
        print(f"可用工具: {tools}")
        
        # 测试工具描述
        descriptions = tm.get_tool_descriptions()
        print(f"工具描述: {list(descriptions.keys())}")
        
        # 测试计算器工具
        result = tm.execute_tool("calculator", {"expression": "2 + 2"})
        print(f"计算器测试: {'成功' if result.success else '失败'}")
        if result.success:
            print(f"   结果: {result.result[:100]}...")
        
        # 测试搜索工具
        search_tool_name = "web_search" if "web_search" in tm.get_available_tools() else "search"
        result = tm.execute_tool(search_tool_name, {"query": "测试查询", "max_results": 2})
        print(f"搜索工具测试: {'成功' if result.success else '失败'}")
        if not result.success:
            print(f"   错误: {result.error_message}")
        
        return True
        
    except Exception as e:
        print(f"工具管理器测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_observation():
    """测试观测系统"""
    print("\\n测试观测系统...")
    
    try:
        from observation.tracer import ExecutionTracer
        from observation.storage import TraceStorage
        from observation.metrics import MetricsCollector
        
        # 测试追踪器
        tracer = ExecutionTracer()
        trace_id = tracer.start_trace("测试任务")
        print(f"轨迹追踪器启动: {trace_id}")
        
        # 测试存储
        storage = TraceStorage()
        stats = storage.get_statistics()
        print(f"存储系统: {stats}")
        
        # 测试指标收集器
        metrics = MetricsCollector()
        real_time = metrics.get_real_time_metrics()
        print(f"指标收集器: 实时指标获取成功")
        
        return True
        
    except Exception as e:
        print(f"观测系统测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_configuration():
    """测试配置系统"""
    print("\\n测试配置系统...")
    
    try:
        from config.settings import get_settings
        
        settings = get_settings()
        print(f"配置加载成功")
        print(f"   模型: Qwen-Plus ({settings.qwen_model})")
        print(f"   调试模式: {settings.debug}")
        print(f"   数据目录: {settings.data_dir}")
        print(f"   Qwen API密钥: {'已设置' if settings.qwen_api_key else '未设置'}")
        
        # 确保目录存在
        os.makedirs(settings.data_dir, exist_ok=True)
        os.makedirs(settings.logs_dir, exist_ok=True)
        print(f"目录创建成功")
        
        return True
        
    except Exception as e:
        print(f"配置系统测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_qwen_integration():
    """测试Qwen-Plus集成"""
    print("\\n测试Qwen-Plus集成...")
    
    try:
        from core.qwen_client import create_qwen_client
        from config.settings import get_settings
        
        settings = get_settings()
        
        if not settings.qwen_api_key:
            print("未配置Qwen API密钥，跳过测试")
            return True
        
        # 创建客户端
        client = create_qwen_client(settings.qwen_api_key)
        print("Qwen客户端创建成功")
        
        # 测试简单对话
        messages = [{"role": "user", "content": "你好，请用一句话介绍你自己。"}]
        response = client.chat.create(messages=messages, max_tokens=100)
        
        if response and response.choices:
            content = response.choices[0].message.content
            print(f"API调用成功")
            print(f"   回复: {content[:50]}...")
            print(f"   Token使用: {response.usage.get('total_tokens', 0)}")
        else:
            print("API调用失败：无响应")
            return False
        
        return True
        
    except Exception as e:
        print(f"Qwen-Plus集成测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主测试函数"""
    print("B1 Agent执行引擎系统测试")
    print("=" * 50)
    
    tests = [
        ("模块导入", test_imports),
        ("配置系统", test_configuration),
        ("工具管理器", test_tool_manager),
        ("观测系统", test_observation),
        ("Qwen-Plus集成", test_qwen_integration),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\\n{test_name}测试")
        print("-" * 30)
        
        if test_func():
            passed += 1
            print(f"{test_name}测试通过")
        else:
            print(f"{test_name}测试失败")
    
    print("\\n" + "=" * 50)
    print(f"测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("所有测试通过！系统运行正常。")
        print("\\n下一步:")
        print("   1. 运行 ./start.sh 启动系统")
        print("   2. 浏览器将自动打开Web界面")
        print("   3. 在界面中输入任务开始测试")
    else:
        print("部分测试失败，请检查系统配置。")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
