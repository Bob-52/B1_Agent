#!/usr/bin/env python3
"""基础使用示例"""
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from core.agent import Agent
from core.tool_manager import ToolManager
from core.memory import Memory
from observation.tracer import ExecutionTracer
from observation.analyzer import DecisionAnalyzer
from observation.metrics import MetricsCollector

class MockLLMClient:
    """模拟LLM客户端，用于演示"""
    
    class Chat:
        class Completions:
            def create(self, **kwargs):
                # 模拟LLM响应
                messages = kwargs.get('messages', [])
                user_message = messages[-1]['content'] if messages else ""
                
                # 简单的模拟响应逻辑
                if "计算" in user_message or "math" in user_message.lower():
                    response_content = """
Thought: 我需要进行数学计算来解决这个问题。
Action: calculator
Action Input: {"expression": "2 + 2"}
"""
                elif "搜索" in user_message or "search" in user_message.lower():
                    response_content = """
Thought: 我需要搜索相关信息来回答这个问题。
Action: search
Action Input: {"query": "Python编程", "max_results": 3}
"""
                elif "文件" in user_message or "file" in user_message.lower():
                    response_content = """
Thought: 我需要进行文件操作来完成这个任务。
Action: file_operations
Action Input: {"operation": "list", "path": "./data"}
"""
                else:
                    response_content = """
Thought: 这个任务已经完成了。
Final Answer: 任务执行完成，感谢您的使用！
"""
                
                class Choice:
                    class Message:
                        def __init__(self, content):
                            self.content = content
                    
                    def __init__(self, content):
                        self.message = self.Message(content)
                
                class Response:
                    def __init__(self, content):
                        self.choices = [Choice(content)]
                
                return Response(response_content)
        
        def __init__(self):
            self.completions = self.Completions()
    
    def __init__(self):
        self.chat = self.Chat()

def demonstrate_basic_usage():
    """演示基础使用"""
    print("B1 Agent执行引擎 - 基础使用演示")
    print("="*50)
    
    # 创建模拟LLM客户端
    mock_llm = MockLLMClient()
    
    # 创建Agent
    agent = Agent(mock_llm, max_steps=5)
    
    # 演示任务列表
    demo_tasks = [
        "计算 15 + 27 的结果",
        "搜索关于Python编程的信息",
        "列出当前目录下的文件",
        "简单的问候任务"
    ]
    
    for i, task in enumerate(demo_tasks, 1):
        print(f"\\n任务 {i}: {task}")
        print("-" * 40)
        
        try:
            # 执行任务
            trace = agent.execute_task(task)
            
            # 显示结果
            print(f"执行结果: {trace.final_result}")
            print(f"执行统计:")
            print(f"   • 总步数: {len(trace.steps)}")
            print(f"   • 执行时间: {trace.total_duration:.2f}秒")
            print(f"   • 是否成功: {'是' if trace.success else '否'}")
            
            # 显示执行步骤
            print(f"📝 执行步骤:")
            for step in trace.steps:
                print(f"   步骤 {step.step_number}:")
                print(f"     思考: {step.thought[:60]}...")
                if step.action:
                    print(f"     行动: {step.action.tool_name}")
                    print(f"     结果: {'成功' if step.action.success else '失败'}")
                print(f"     观察: {step.observation[:60]}...")
                print()
            
        except Exception as e:
            print(f"执行失败: {str(e)}")
        
        print("-" * 40)

def demonstrate_observation_system():
    """演示观测系统"""
    print("\\n观测系统演示")
    print("="*50)
    
    # 创建观测组件
    tracer = ExecutionTracer()
    analyzer = DecisionAnalyzer()
    metrics_collector = MetricsCollector()
    
    # 创建模拟执行轨迹
    trace_id = tracer.start_trace("演示任务：计算和搜索")
    
    # 模拟一些执行步骤
    from core.models import ExecutionStep, ToolCall
    from datetime import datetime
    
    # 第一步：思考
    step1 = ExecutionStep(
        step_number=1,
        timestamp=datetime.now(),
        thought="我需要先进行数学计算，然后搜索相关信息。",
        duration=0.5
    )
    
    # 第二步：计算
    step2 = ExecutionStep(
        step_number=2,
        timestamp=datetime.now(),
        thought="现在执行计算任务。",
        action=ToolCall(
            tool_name="calculator",
            parameters={"expression": "10 * 5 + 3"},
            result="计算结果: 53",
            success=True,
            duration=0.2
        ),
        observation="计算完成，结果是53",
        duration=0.7
    )
    
    # 第三步：搜索
    step3 = ExecutionStep(
        step_number=3,
        timestamp=datetime.now(),
        thought="现在搜索相关信息。",
        action=ToolCall(
            tool_name="search",
            parameters={"query": "数学计算方法", "max_results": 3},
            result="找到了3个相关结果",
            success=True,
            duration=1.2
        ),
        observation="搜索完成，获得了有用的信息",
        duration=1.5
    )
    
    # 记录步骤
    for step in [step1, step2, step3]:
        tracer.record_step(step)
    
    # 完成轨迹
    completed_trace = tracer.end_trace("任务完成：计算结果为53，并获得了相关信息", True)
    
    # 分析轨迹
    analysis = analyzer.analyze_trace(completed_trace)
    
    # 收集指标
    metrics = metrics_collector.collect_trace_metrics(completed_trace)
    
    # 显示分析结果
    print("轨迹分析结果:")
    print(f"   轨迹ID: {completed_trace.trace_id}")
    print(f"   任务: {completed_trace.task}")
    print(f"   成功: {completed_trace.success}")
    print(f"   总步数: {len(completed_trace.steps)}")
    
    print("\\n性能分析:")
    overall_perf = analysis.get('overall_performance', {})
    print(f"   任务完成: {overall_perf.get('task_completed', False)}")
    print(f"   行动成功率: {overall_perf.get('action_success_rate', 0):.2f}")
    print(f"   平均步骤时长: {overall_perf.get('average_step_duration', 0):.2f}秒")
    
    print("\\n推理质量:")
    reasoning = analysis.get('reasoning_quality', {})
    print(f"   思考总数: {reasoning.get('total_thoughts', 0)}")
    print(f"   平均思考长度: {reasoning.get('average_thought_length', 0):.1f}字符")
    print(f"   连贯性分数: {reasoning.get('coherence_score', 0):.2f}")
    
    print("\\n工具使用:")
    tool_selection = analysis.get('tool_selection', {})
    tool_usage = tool_selection.get('tool_usage_distribution', {})
    for tool_name, count in tool_usage.items():
        print(f"   {tool_name}: {count}次")
    
    print("\\n执行指标:")
    exec_metrics = metrics.get('execution_metrics', {})
    print(f"   总执行时间: {exec_metrics.get('total_duration', 0):.2f}秒")
    print(f"   成功步骤: {exec_metrics.get('successful_steps', 0)}")
    print(f"   失败步骤: {exec_metrics.get('failed_steps', 0)}")
    print(f"   每分钟步数: {exec_metrics.get('steps_per_minute', 0):.1f}")

def demonstrate_tool_usage():
    """演示工具使用"""
    print("\\n工具使用演示")
    print("="*50)
    
    # 创建工具管理器
    tool_manager = ToolManager()
    
    # 显示可用工具
    print("可用工具:")
    for tool_name, description in tool_manager.get_tool_descriptions().items():
        print(f"   • {tool_name}: {description}")
    
    # 演示工具调用
    print("\\n🧮 计算器工具演示:")
    calc_result = tool_manager.execute_tool("calculator", {"expression": "2 ** 10 + 5 * 3"})
    print(f"   表达式: 2 ** 10 + 5 * 3")
    print(f"   结果: {calc_result.result if calc_result.success else calc_result.error_message}")
    print(f"   执行时间: {calc_result.duration:.3f}秒")
    
    print("\\n搜索工具演示:")
    search_result = tool_manager.execute_tool("search", {"query": "人工智能", "max_results": 2})
    print(f"   查询: 人工智能")
    print(f"   结果预览: {search_result.result[:100] if search_result.success else search_result.error_message}...")
    print(f"   执行时间: {search_result.duration:.3f}秒")
    
    print("\\n文件工具演示:")
    file_result = tool_manager.execute_tool("file_operations", {"operation": "exists", "path": "./data"})
    print(f"   操作: 检查./data目录是否存在")
    print(f"   结果: {file_result.result if file_result.success else file_result.error_message}")
    print(f"   执行时间: {file_result.duration:.3f}秒")
    
    # 显示工具使用统计
    print("\\n工具使用统计:")
    stats = tool_manager.get_tool_usage_stats()
    for tool_name, tool_stats in stats['tool_stats'].items():
        print(f"   {tool_name}:")
        print(f"     使用次数: {tool_stats['usage_count']}")
        print(f"     使用比例: {tool_stats['usage_percentage']:.1f}%")

if __name__ == "__main__":
    try:
        # 确保数据目录存在
        os.makedirs("./data", exist_ok=True)
        os.makedirs("./logs", exist_ok=True)
        
        # 运行演示
        demonstrate_basic_usage()
        demonstrate_observation_system()
        demonstrate_tool_usage()
        
        print("\\n演示完成！")
        print("\\n提示:")
        print("   • 运行 python main.py 启动Web界面")
        print("   • 配置OpenAI API密钥以使用真实的LLM")
        print("   • 查看 ./data 目录下的执行数据")
        
    except Exception as e:
        print(f"\\n演示失败: {str(e)}")
        import traceback
        traceback.print_exc()
