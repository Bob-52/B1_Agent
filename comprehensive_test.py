#!/usr/bin/env python3
"""
B1 Agent执行引擎综合测试脚本
用于验证系统是否满足所有技术要求
"""
import sys
import os
import time
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from core.agent import Agent
from core.qwen_client import create_qwen_client
from observation.tracer import ExecutionTracer
from observation.analyzer import DecisionAnalyzer
from observation.metrics import MetricsCollector
from observation.storage import TraceStorage
from config import get_settings

class ComprehensiveTestSuite:
    """综合测试套件"""
    
    def __init__(self):
        self.settings = get_settings()
        self.test_results = []
        self.failed_tests = []
        
        # 初始化组件
        self.tracer = ExecutionTracer()
        self.analyzer = DecisionAnalyzer()
        self.metrics = MetricsCollector()
        self.storage = TraceStorage()
        
        # 初始化Agent
        if self.settings.qwen_api_key:
            self.llm_client = create_qwen_client(self.settings.qwen_api_key)
            self.agent = Agent(self.llm_client, max_steps=10)
            print("Agent初始化成功")
        else:
            raise ValueError("未配置Qwen API密钥")
    
    def run_all_tests(self):
        """运行所有测试"""
        print("开始B1 Agent执行引擎综合测试")
        print("=" * 60)
        
        test_categories = [
            ("ReAct模式基础功能测试", self.test_react_basic),
            ("工具调用功能测试", self.test_tool_usage),
            ("复合任务处理测试", self.test_complex_tasks),
            ("错误处理和恢复测试", self.test_error_handling),
            ("观测系统功能测试", self.test_observation_system),
            ("性能指标测试", self.test_performance_metrics),
            ("可视化分析测试", self.test_visualization_analysis),
        ]
        
        total_tests = 0
        passed_tests = 0
        
        for category_name, test_method in test_categories:
            print(f"\n{category_name}")
            print("-" * 40)
            
            category_results = test_method()
            total_tests += len(category_results)
            passed_tests += sum(1 for result in category_results if result['passed'])
            
            for result in category_results:
                status = "通过" if result['passed'] else "失败"
                print(f"   {result['name']}: {status}")
                if not result['passed']:
                    print(f"      原因: {result.get('reason', '未知')}")
        
        # 生成测试报告
        self.generate_test_report(total_tests, passed_tests)
        
        return passed_tests, total_tests
    
    def test_react_basic(self) -> List[Dict]:
        """测试ReAct模式基础功能"""
        tests = [
            {
                "name": "简单计算任务",
                "task": "计算 (15 + 27) * 3 的结果",
                "expected_tools": ["calculator"],
                "expected_steps_min": 1,
                "expected_steps_max": 3
            },
            {
                "name": "搜索任务",
                "task": "搜索关于人工智能的信息",
                "expected_tools": ["search"],
                "expected_steps_min": 1,
                "expected_steps_max": 3
            },
            {
                "name": "文件操作任务",
                "task": "检查data目录是否存在",
                "expected_tools": ["file_operations"],
                "expected_steps_min": 1,
                "expected_steps_max": 2
            }
        ]
        
        results = []
        for test in tests:
            result = self._execute_single_test(test)
            results.append(result)
        
        return results
    
    def test_tool_usage(self) -> List[Dict]:
        """测试工具使用功能"""
        tests = [
            {
                "name": "计算器工具测试",
                "task": "计算圆周率的近似值，使用公式 π ≈ 22/7",
                "expected_tools": ["calculator"],
                "validate_func": self._validate_calculator_usage
            },
            {
                "name": "搜索工具测试",
                "task": "搜索机器学习的定义",
                "expected_tools": ["search"],
                "validate_func": self._validate_search_usage
            },
            {
                "name": "文件工具测试", 
                "task": "列出data目录下的所有文件",
                "expected_tools": ["file_operations"],
                "validate_func": self._validate_file_usage
            }
        ]
        
        results = []
        for test in tests:
            result = self._execute_single_test(test)
            results.append(result)
        
        return results
    
    def test_complex_tasks(self) -> List[Dict]:
        """测试复合任务处理"""
        tests = [
            {
                "name": "多步推理任务",
                "task": "先计算100的平方根，然后搜索这个数字在数学中的意义",
                "expected_tools": ["calculator", "search"],
                "expected_steps_min": 2,
                "expected_steps_max": 5
            },
            {
                "name": "决策分析任务",
                "task": "我想学习编程，请搜索Python学习资源，然后计算如果我每天学习2小时，一个月能学习多少小时",
                "expected_tools": ["search", "calculator"],
                "expected_steps_min": 2,
                "expected_steps_max": 6
            }
        ]
        
        results = []
        for test in tests:
            result = self._execute_single_test(test)
            results.append(result)
        
        return results
    
    def test_error_handling(self) -> List[Dict]:
        """测试错误处理和恢复"""
        tests = [
            {
                "name": "计算错误处理",
                "task": "计算 1 除以 0 的结果",
                "expected_tools": ["calculator"],
                "validate_func": self._validate_error_handling
            },
            {
                "name": "文件不存在处理",
                "task": "读取不存在的文件 /nonexistent/test.txt",
                "expected_tools": ["file_operations"],
                "validate_func": self._validate_file_error_handling
            }
        ]
        
        results = []
        for test in tests:
            result = self._execute_single_test(test)
            results.append(result)
        
        return results
    
    def test_observation_system(self) -> List[Dict]:
        """测试观测系统功能"""
        results = []
        
        # 执行一个任务用于观测测试
        test_task = "计算 50 + 30 的结果，然后搜索这个数字的含义"
        trace = self.agent.execute_task(test_task)
        
        # 测试轨迹捕获
        trace_test = {
            "name": "轨迹捕获功能",
            "passed": len(trace.steps) > 0 and trace.trace_id is not None,
            "reason": "轨迹为空或无ID" if len(trace.steps) == 0 else None
        }
        results.append(trace_test)
        
        # 测试决策分析
        try:
            analysis = self.analyzer.analyze_trace(trace)
            decision_test = {
                "name": "决策分析功能",
                "passed": 'reasoning_quality' in analysis and 'tool_selection' in analysis,
                "reason": "分析结果缺少关键字段" if 'reasoning_quality' not in analysis else None
            }
        except Exception as e:
            decision_test = {
                "name": "决策分析功能",
                "passed": False,
                "reason": f"分析失败: {str(e)}"
            }
        results.append(decision_test)
        
        # 测试性能指标收集
        try:
            metrics = self.metrics.collect_trace_metrics(trace)
            metrics_test = {
                "name": "性能指标收集",
                "passed": 'execution_metrics' in metrics and 'performance_metrics' in metrics,
                "reason": "指标数据不完整" if 'execution_metrics' not in metrics else None
            }
        except Exception as e:
            metrics_test = {
                "name": "性能指标收集",
                "passed": False,
                "reason": f"指标收集失败: {str(e)}"
            }
        results.append(metrics_test)
        
        # 测试数据存储
        try:
            save_success = self.storage.save_trace(trace)
            storage_test = {
                "name": "轨迹数据存储",
                "passed": save_success,
                "reason": "存储失败" if not save_success else None
            }
        except Exception as e:
            storage_test = {
                "name": "轨迹数据存储", 
                "passed": False,
                "reason": f"存储异常: {str(e)}"
            }
        results.append(storage_test)
        
        return results
    
    def test_performance_metrics(self) -> List[Dict]:
        """测试性能指标功能"""
        results = []
        
        # 执行测试任务
        test_task = "计算 25 * 4 的结果"
        start_time = time.time()
        trace = self.agent.execute_task(test_task)
        end_time = time.time()
        
        # 测试执行时间记录
        duration_test = {
            "name": "执行时间记录",
            "passed": trace.total_duration > 0 and trace.total_duration < (end_time - start_time) + 5,
            "reason": "执行时间记录异常" if trace.total_duration <= 0 else None
        }
        results.append(duration_test)
        
        # 测试Token消耗统计
        token_test = {
            "name": "Token消耗统计",
            "passed": trace.total_tokens >= 0,  # 允许为0（模拟环境）
            "reason": "Token统计异常" if trace.total_tokens < 0 else None
        }
        results.append(token_test)
        
        # 测试步骤统计
        steps_test = {
            "name": "执行步骤统计",
            "passed": len(trace.steps) > 0 and trace.total_steps == len(trace.steps),
            "reason": "步骤统计不一致" if trace.total_steps != len(trace.steps) else None
        }
        results.append(steps_test)
        
        return results
    
    def test_visualization_analysis(self) -> List[Dict]:
        """测试可视化分析功能"""
        results = []
        
        # 执行测试任务
        test_task = "搜索Python编程语言的信息"
        trace = self.agent.execute_task(test_task)
        
        # 测试轨迹分析
        try:
            analysis = self.analyzer.analyze_trace(trace)
            
            # 检查分析维度
            required_dimensions = ['overall_performance', 'reasoning_quality', 'tool_selection', 'execution_patterns']
            missing_dimensions = [dim for dim in required_dimensions if dim not in analysis]
            
            analysis_test = {
                "name": "多维度数据分析",
                "passed": len(missing_dimensions) == 0,
                "reason": f"缺少分析维度: {missing_dimensions}" if missing_dimensions else None
            }
            results.append(analysis_test)
            
        except Exception as e:
            analysis_test = {
                "name": "多维度数据分析",
                "passed": False,
                "reason": f"分析失败: {str(e)}"
            }
            results.append(analysis_test)
        
        # 测试轨迹搜索功能
        try:
            # 保存轨迹
            self.storage.save_trace(trace)
            
            # 搜索轨迹
            search_results = self.storage.search_traces("Python")
            search_test = {
                "name": "轨迹搜索功能",
                "passed": len(search_results) > 0,
                "reason": "搜索无结果" if len(search_results) == 0 else None
            }
            results.append(search_test)
            
        except Exception as e:
            search_test = {
                "name": "轨迹搜索功能",
                "passed": False,
                "reason": f"搜索失败: {str(e)}"
            }
            results.append(search_test)
        
        return results
    
    def _execute_single_test(self, test_config: Dict) -> Dict:
        """执行单个测试"""
        try:
            print(f"      执行: {test_config['name']}")
            
            # 执行任务
            trace = self.agent.execute_task(test_config['task'])
            
            # 基本验证
            result = {
                "name": test_config['name'],
                "task": test_config['task'],
                "trace_id": trace.trace_id,
                "passed": True,
                "reason": None,
                "details": {}
            }
            
            # 检查是否有预期的工具调用
            if 'expected_tools' in test_config:
                used_tools = [step.action.tool_name for step in trace.steps if step.action]
                expected_tools = test_config['expected_tools']
                
                missing_tools = [tool for tool in expected_tools if tool not in used_tools]
                if missing_tools:
                    result['passed'] = False
                    result['reason'] = f"未使用预期工具: {missing_tools}"
                
                result['details']['used_tools'] = used_tools
                result['details']['expected_tools'] = expected_tools
            
            # 检查执行步数
            if 'expected_steps_min' in test_config:
                min_steps = test_config['expected_steps_min']
                max_steps = test_config.get('expected_steps_max', min_steps + 2)
                
                actual_steps = len(trace.steps)
                if actual_steps < min_steps or actual_steps > max_steps:
                    result['passed'] = False
                    result['reason'] = f"执行步数异常: {actual_steps} (预期: {min_steps}-{max_steps})"
                
                result['details']['steps_count'] = actual_steps
                result['details']['expected_steps_range'] = f"{min_steps}-{max_steps}"
            
            # 自定义验证函数
            if 'validate_func' in test_config:
                custom_result = test_config['validate_func'](trace)
                if not custom_result.get('passed', True):
                    result['passed'] = False
                    result['reason'] = custom_result.get('reason', '自定义验证失败')
            
            # 记录基本信息
            result['details'].update({
                'duration': trace.total_duration,
                'success': trace.success,
                'final_result': trace.final_result[:100] + "..." if len(trace.final_result) > 100 else trace.final_result
            })
            
            self.test_results.append(result)
            
            if not result['passed']:
                self.failed_tests.append(result)
            
            return result
            
        except Exception as e:
            error_result = {
                "name": test_config['name'],
                "task": test_config['task'],
                "passed": False,
                "reason": f"执行异常: {str(e)}",
                "details": {"error": str(e)}
            }
            
            self.failed_tests.append(error_result)
            return error_result
    
    def _validate_calculator_usage(self, trace) -> Dict:
        """验证计算器使用"""
        for step in trace.steps:
            if step.action and step.action.tool_name == "calculator":
                if step.action.success and step.action.result:
                    return {"passed": True}
        
        return {"passed": False, "reason": "计算器调用失败或无结果"}
    
    def _validate_search_usage(self, trace) -> Dict:
        """验证搜索使用"""
        for step in trace.steps:
            if step.action and step.action.tool_name == "search":
                if step.action.success and step.action.result:
                    return {"passed": True}
        
        return {"passed": False, "reason": "搜索调用失败或无结果"}
    
    def _validate_file_usage(self, trace) -> Dict:
        """验证文件操作使用"""
        for step in trace.steps:
            if step.action and step.action.tool_name == "file_operations":
                if step.action.success and step.action.result:
                    return {"passed": True}
        
        return {"passed": False, "reason": "文件操作调用失败或无结果"}
    
    def _validate_error_handling(self, trace) -> Dict:
        """验证错误处理"""
        # 检查是否有错误处理
        has_error = False
        has_recovery = False
        
        for step in trace.steps:
            if step.action and not step.action.success:
                has_error = True
            
            if has_error and step.thought and ("错误" in step.thought or "失败" in step.thought):
                has_recovery = True
                break
        
        if has_error and has_recovery:
            return {"passed": True}
        elif has_error:
            return {"passed": False, "reason": "有错误但无恢复处理"}
        else:
            return {"passed": False, "reason": "未触发预期错误"}
    
    def _validate_file_error_handling(self, trace) -> Dict:
        """验证文件错误处理"""
        for step in trace.steps:
            if step.action and step.action.tool_name == "file_operations":
                if not step.action.success and step.action.error_message:
                    return {"passed": True}
        
        return {"passed": False, "reason": "未正确处理文件错误"}
    
    def generate_test_report(self, total_tests: int, passed_tests: int):
        """生成测试报告"""
        print("\n" + "=" * 60)
        print("测试报告")
        print("=" * 60)
        
        print(f"总测试数: {total_tests}")
        print(f"通过测试: {passed_tests}")
        print(f"失败测试: {total_tests - passed_tests}")
        print(f"通过率: {passed_tests/total_tests*100:.1f}%")
        
        if self.failed_tests:
            print("\n失败测试详情:")
            for test in self.failed_tests:
                print(f"   • {test['name']}: {test['reason']}")
        
        # 保存详细报告
        report_data = {
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total_tests": total_tests,
                "passed_tests": passed_tests,
                "failed_tests": total_tests - passed_tests,
                "pass_rate": passed_tests/total_tests*100
            },
            "test_results": self.test_results,
            "failed_tests": self.failed_tests
        }
        
        report_file = Path("data") / f"test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        report_file.parent.mkdir(exist_ok=True)
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"\n详细报告已保存到: {report_file}")
        
        # 生成改进建议
        self.generate_improvement_suggestions()
    
    def generate_improvement_suggestions(self):
        """生成改进建议"""
        print("\n改进建议:")
        
        suggestions = []
        
        # 分析失败测试
        tool_failures = [test for test in self.failed_tests if "工具" in test['name']]
        if tool_failures:
            suggestions.append("• 工具调用机制需要优化，确保工具能正确执行并返回结果")
        
        error_handling_failures = [test for test in self.failed_tests if "错误处理" in test['name']]
        if error_handling_failures:
            suggestions.append("• 错误处理和恢复机制需要增强")
        
        observation_failures = [test for test in self.failed_tests if any(keyword in test['name'] for keyword in ['观测', '分析', '指标'])]
        if observation_failures:
            suggestions.append("• 观测系统功能需要完善，确保数据收集和分析的完整性")
        
        if not suggestions:
            suggestions.append("• 系统运行良好，可以考虑添加更多高级功能")
        
        for suggestion in suggestions:
            print(f"   {suggestion}")

def main():
    """主函数"""
    try:
        # 确保数据目录存在
        os.makedirs("./data", exist_ok=True)
        os.makedirs("./logs", exist_ok=True)
        
        # 运行综合测试
        test_suite = ComprehensiveTestSuite()
        passed, total = test_suite.run_all_tests()
        
        print(f"\n测试完成: {passed}/{total} 通过")
        
        if passed == total:
            print("所有测试通过！Agent系统满足所有要求。")
        else:
            print(f"{total - passed} 个测试失败，需要进行改进。")
        
        return passed == total
        
    except Exception as e:
        print(f"测试执行失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
