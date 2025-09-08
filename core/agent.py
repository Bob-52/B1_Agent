"""Agent主控制器"""
import time
from datetime import datetime
from typing import Optional, Dict, Any, List

from .models import ExecutionTrace, ExecutionStep, AgentState
from .react_engine import ReActEngine
from .tool_manager import ToolManager
from .memory import Memory


class Agent:
    """Agent主控制器"""
    
    def __init__(self, llm_client, max_steps: int = 10, use_real_search: bool = True, enable_optimizations: bool = True):
        self.llm_client = llm_client
        self.max_steps = max_steps
        self.enable_optimizations = enable_optimizations
        
        # 初始化组件
        self.tool_manager = ToolManager(use_real_search=use_real_search)
        self.memory = Memory()
        self.react_engine = ReActEngine(llm_client, self.tool_manager, self.memory)
        
        # 初始化优化器
        if enable_optimizations:
            from .thought_quality_assessor import ThoughtQualityAssessor
            from .token_efficiency_balancer import TokenEfficiencyBalancer
            from .task_behavior_adapter import TaskBehaviorAdapter
            
            self.quality_assessor = ThoughtQualityAssessor()
            self.token_balancer = TokenEfficiencyBalancer()
            self.task_adapter = TaskBehaviorAdapter()
        else:
            self.quality_assessor = None
            self.token_balancer = None
            self.task_adapter = None
        
        # 当前执行轨迹
        self.current_trace: Optional[ExecutionTrace] = None
        
    def execute_task(self, task: str) -> ExecutionTrace:
        """执行任务"""
        # 创建新的执行轨迹
        self.current_trace = ExecutionTrace(
            task=task,
            start_time=datetime.now()
        )
        
        # 重置记忆和状态
        self.memory.clear()
        self.memory.update_state(
            current_task=task,
            is_running=True,
            max_steps=self.max_steps,
            available_tools=self.tool_manager.get_available_tools()
        )
        
        try:
            # 1. *** 任务行为适配 ***
            optimization_config = {}
            if self.task_adapter:
                optimization_config = self.task_adapter.get_adapted_config(task)
                current_max_steps = optimization_config.get('max_steps', self.max_steps)
                self.memory.update_state(max_steps=current_max_steps)
            else:
                current_max_steps = self.max_steps

            # 重置搜索计数器
            self.react_engine.search_attempts = 0
            
            # 执行ReAct循环
            for step_num in range(1, current_max_steps + 1):
                print(f"\n执行步骤 {step_num}/{current_max_steps}...")
                
                # 2. *** 思维质量评估与Token效率平衡 ***
                if self.quality_assessor and self.token_balancer and self.current_trace.steps:
                    last_step = self.current_trace.steps[-1]
                    quality_metrics = self.quality_assessor.assess_step_quality(last_step.thought, task)
                    
                    strategy = self.token_balancer.get_optimization_strategy(
                        self.token_balancer.classify_task_complexity(task),
                        step_num,
                        self.current_trace.total_tokens,
                        quality_metrics.overall_quality,
                        self.current_trace.total_duration
                    )
                    
                    # 更新优化配置
                    optimization_config['execution_mode'] = strategy.get('mode')
                    optimization_config['token_limit'] = strategy.get('token_limit')
                    if strategy['suggestions']:
                        optimization_config['quality_hint'] = strategy['suggestions'][0]

                # 执行单步
                step = self.react_engine.execute_step(task, step_num, optimization_config)
                
                # 更新Token计数
                if self.current_trace.steps:
                     self.current_trace.total_tokens += self.current_trace.steps[-1].tokens_used
                
                self.current_trace.steps.append(step)
                
                print(f"思考: {step.thought[:100]}...")
                if step.action:
                    print(f"行动: {step.action.tool_name}")
                print(f"观察: {step.observation[:100]}...")
                
                # 检查是否完成
                if self.react_engine.is_task_complete(step):
                    self.current_trace.success = True
                    # 清理最终结果，移除"任务完成:"前缀
                    final_result = step.observation
                    if final_result.startswith("任务完成: "):
                        final_result = final_result[5:].strip()
                    self.current_trace.final_result = final_result
                    break
                
                # 检查是否有错误需要中止
                if self._should_abort(step):
                    self.current_trace.final_result = f"执行中止: {step.observation}"
                    break
            
            else:
                # 达到最大步数限制
                self.current_trace.final_result = f"达到最大步数限制({current_max_steps})，任务未完成"
        
        except Exception as e:
            self.current_trace.final_result = f"执行异常: {str(e)}"
            print(f"Agent执行异常: {str(e)}")
        
        finally:
            # 完成执行
            self._finalize_trace()
            self.memory.update_state(is_running=False)
        
        return self.current_trace
    
    def _should_abort(self, step: ExecutionStep) -> bool:
        """判断是否应该中止执行"""
        # 检查连续错误
        recent_steps = self.memory.get_recent_steps(3)
        if len(recent_steps) >= 3:
            error_count = sum(1 for s in recent_steps if s.action and not s.action.success)
            if error_count >= 3:
                self.memory.add_context("检测到连续3次工具执行失败，中止任务。")
                return True
        
        # *** 循环状态检测 ***
        if len(recent_steps) >= 3:
            # 检查重复工具调用
            last_three_actions = [s.action for s in recent_steps if s.action]
            if len(last_three_actions) == 3:
                if (last_three_actions[0].tool_name == last_three_actions[1].tool_name == last_three_actions[2].tool_name and
                    last_three_actions[0].parameters == last_three_actions[1].parameters == last_three_actions[2].parameters):
                    self.memory.add_context("检测到连续3次重复的工具调用，中止任务以防循环。")
                    return True
            
            # 检查重复思考模式
            last_three_thoughts = [s.thought for s in recent_steps]
            if len(last_three_thoughts) == 3:
                similarity1 = self._calculate_text_similarity(last_three_thoughts[0], last_three_thoughts[1])
                similarity2 = self._calculate_text_similarity(last_three_thoughts[1], last_three_thoughts[2])
                if similarity1 > 0.9 and similarity2 > 0.9:
                    self.memory.add_context("检测到连续3次高度相似的思考，中止任务以防循环。")
                    return True

        # 检查思考质量（简单的启发式规则）
        if len(step.thought.strip()) < 10:
            return True
        
        return False

    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度（用于循环检测）"""
        if not text1 or not text2:
            return 0.0
        
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
    
    def _finalize_trace(self) -> None:
        """完成轨迹记录"""
        if not self.current_trace:
            return
        
        self.current_trace.end_time = datetime.now()
        self.current_trace.total_steps = len(self.current_trace.steps)
        
        # 计算总时长和Token数
        total_duration = 0
        total_tokens = 0
        
        for step in self.current_trace.steps:
            total_duration += step.duration
            total_tokens += step.tokens_used
        
        self.current_trace.total_duration = total_duration
        self.current_trace.total_tokens = total_tokens
        
        # 添加元数据
        self.current_trace.metadata = {
            "tool_usage": self.memory.get_tool_usage_history(),
            "execution_summary": self.react_engine.get_execution_summary(),
            "final_state": self.memory.get_state_summary()
        }
    
    def get_current_state(self) -> Dict[str, Any]:
        """获取当前状态"""
        return {
            "is_running": self.memory.agent_state.is_running,
            "current_step": self.memory.agent_state.current_step,
            "max_steps": self.memory.agent_state.max_steps,
            "current_task": self.memory.agent_state.current_task,
            "memory_summary": self.memory.get_state_summary(),
            "tool_stats": self.tool_manager.get_tool_usage_stats()
        }
    
    def get_execution_history(self) -> List[ExecutionStep]:
        """获取执行历史"""
        return self.memory.execution_steps
    
    def add_custom_tool(self, tool) -> None:
        """添加自定义工具"""
        self.tool_manager.register_tool(tool)
        
        # 更新可用工具列表
        if self.memory.agent_state:
            self.memory.agent_state.available_tools = self.tool_manager.get_available_tools()
    
    def get_tool_help(self, tool_name: str = None) -> str:
        """获取工具帮助"""
        return self.tool_manager.get_tool_help(tool_name)
    
    def reset(self) -> None:
        """重置Agent状态"""
        self.memory.clear()
        self.current_trace = None
        
        # 重置工具使用统计（可选）
        for tool in self.tool_manager.tools.values():
            tool.usage_count = 0
    
    def analyze_performance(self) -> Dict[str, Any]:
        """分析性能表现"""
        if not self.current_trace or not self.current_trace.steps:
            return {"error": "没有可分析的执行数据"}
        
        steps = self.current_trace.steps
        
        # 基本统计
        total_duration = sum(step.duration for step in steps)
        avg_duration = total_duration / len(steps) if steps else 0
        
        # 工具使用分析
        tool_success_rate = {}
        tool_usage_count = {}
        
        for step in steps:
            if step.action:
                tool_name = step.action.tool_name
                tool_usage_count[tool_name] = tool_usage_count.get(tool_name, 0) + 1
                
                if tool_name not in tool_success_rate:
                    tool_success_rate[tool_name] = {"success": 0, "total": 0}
                
                tool_success_rate[tool_name]["total"] += 1
                if step.action.success:
                    tool_success_rate[tool_name]["success"] += 1
        
        # 计算成功率
        for tool_name in tool_success_rate:
            stats = tool_success_rate[tool_name]
            stats["rate"] = stats["success"] / stats["total"] if stats["total"] > 0 else 0
        
        return {
            "execution_summary": {
                "total_steps": len(steps),
                "total_duration": total_duration,
                "average_step_duration": avg_duration,
                "task_completed": self.current_trace.success,
                "final_result": self.current_trace.final_result
            },
            "tool_analysis": {
                "usage_count": tool_usage_count,
                "success_rates": tool_success_rate,
                "most_used_tool": max(tool_usage_count.items(), key=lambda x: x[1])[0] if tool_usage_count else None
            },
            "performance_metrics": {
                "steps_per_minute": len(steps) / (total_duration / 60) if total_duration > 0 else 0,
                "average_thought_length": sum(len(step.thought) for step in steps) / len(steps) if steps else 0,
                "error_rate": sum(1 for step in steps if step.action and not step.action.success) / len(steps) if steps else 0
            },
            "optimization_metrics": self._get_optimization_metrics() if self.enable_optimizations else {}
        }
    
    def _get_optimization_metrics(self) -> Dict[str, Any]:
        """获取优化指标"""
        if not self.enable_optimizations or not self.current_trace:
            return {}
        
        metrics = {}
        
        # 思维质量指标
        if self.quality_assessor:
            quality_trend = self.quality_assessor.get_quality_trend()
            metrics["thought_quality"] = quality_trend
        
        # Token效率指标
        if self.token_balancer:
            efficiency_report = self.token_balancer.get_efficiency_report()
            metrics["token_efficiency"] = efficiency_report
        
        # 任务适配分析
        if self.task_adapter:
            pattern_analysis = self.task_adapter.analyze_execution_pattern(self.current_trace)
            metrics["behavior_pattern"] = pattern_analysis
        
        return metrics
    
    def get_optimization_report(self) -> Dict[str, Any]:
        """获取优化报告"""
        if not self.enable_optimizations:
            return {"status": "optimizations_disabled"}
        
        report = {
            "optimization_status": "enabled",
            "current_performance": self._get_optimization_metrics(),
            "improvement_suggestions": []
        }
        
        # 收集改进建议
        if self.quality_assessor and self.current_trace and self.current_trace.steps:
            last_step = self.current_trace.steps[-1]
            context = [s.thought for s in self.current_trace.steps[:-1]]
            quality_metrics = self.quality_assessor.assess_step_quality(
                last_step.thought, self.current_trace.task, context
            )
            suggestions = self.quality_assessor.get_improvement_suggestions(quality_metrics)
            report["improvement_suggestions"].extend(suggestions)
        
        if self.task_adapter and self.current_trace:
            pattern_suggestions = self.task_adapter._suggest_pattern_optimizations(self.current_trace)
            report["improvement_suggestions"].extend(pattern_suggestions)
        
        return report
