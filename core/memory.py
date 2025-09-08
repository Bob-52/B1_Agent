"""Agent记忆和状态管理模块"""
from typing import List, Dict, Any, Optional
from .models import ExecutionStep, AgentState


class Memory:
    """Agent记忆管理器"""
    
    def __init__(self, max_context_length: int = 10):
        self.max_context_length = max_context_length
        self.context_history: List[str] = []
        self.execution_steps: List[ExecutionStep] = []
        self.agent_state = AgentState()
    
    def add_context(self, context: str) -> None:
        """添加上下文信息"""
        self.context_history.append(context)
        
        # 保持上下文长度限制
        if len(self.context_history) > self.max_context_length:
            self.context_history.pop(0)
    
    def add_execution_step(self, step: ExecutionStep) -> None:
        """添加执行步骤"""
        self.execution_steps.append(step)
        
        # 更新Agent状态
        self.agent_state.current_step = len(self.execution_steps)
        self.agent_state.execution_history.append(
            f"Step {step.step_number}: {step.thought[:100]}..."
        )
    
    def get_context(self) -> str:
        """获取当前上下文"""
        if not self.context_history:
            return ""
        
        return "\n".join([
            "=== 执行历史 ===",
            *self.context_history[-5:],  # 最近5条记录
            "=== 当前状态 ===",
            f"已执行步骤: {self.agent_state.current_step}",
            f"最大步骤限制: {self.agent_state.max_steps}",
        ])
    
    def get_recent_steps(self, count: int = 3) -> List[ExecutionStep]:
        """获取最近的执行步骤"""
        return self.execution_steps[-count:] if self.execution_steps else []
    
    def get_tool_usage_history(self) -> Dict[str, int]:
        """获取工具使用历史统计"""
        tool_usage = {}
        for step in self.execution_steps:
            if step.action and step.action.tool_name:
                tool_name = step.action.tool_name
                tool_usage[tool_name] = tool_usage.get(tool_name, 0) + 1
        return tool_usage
    
    def clear(self) -> None:
        """清空记忆"""
        self.context_history.clear()
        self.execution_steps.clear()
        self.agent_state = AgentState()
    
    def update_state(self, **kwargs) -> None:
        """更新Agent状态"""
        for key, value in kwargs.items():
            if hasattr(self.agent_state, key):
                setattr(self.agent_state, key, value)
    
    def get_state_summary(self) -> Dict[str, Any]:
        """获取状态摘要"""
        return {
            "total_steps": len(self.execution_steps),
            "context_items": len(self.context_history),
            "current_task": self.agent_state.current_task,
            "is_running": self.agent_state.is_running,
            "tool_usage": self.get_tool_usage_history(),
            "recent_thoughts": [
                step.thought[:50] + "..." if len(step.thought) > 50 else step.thought
                for step in self.get_recent_steps(3)
            ]
        }
