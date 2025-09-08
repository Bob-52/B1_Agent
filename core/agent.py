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
    
    def __init__(self, llm_client, max_steps: int = 10, use_real_search: bool = True):
        self.llm_client = llm_client
        self.max_steps = max_steps
        
        # 初始化组件
        self.tool_manager = ToolManager(use_real_search=use_real_search)
        self.memory = Memory()
        self.react_engine = ReActEngine(llm_client, self.tool_manager, self.memory)
        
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
            # 重置搜索计数器
            self.react_engine.search_attempts = 0
            
            # 执行ReAct循环
            for step_num in range(1, self.max_steps + 1):
                print(f"\\n执行步骤 {step_num}/{self.max_steps}...")
                
                # 执行单步
                step = self.react_engine.execute_step(task, step_num)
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
                self.current_trace.final_result = f"达到最大步数限制({self.max_steps})，任务未完成"
        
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
            error_count = sum(1 for s in recent_steps 
                            if s.action and not s.action.success)
            if error_count >= 3:
                return True
        
        # 检查思考质量（简单的启发式规则）
        if len(step.thought.strip()) < 10:
            return True
        
        return False
    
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
            }
        }
