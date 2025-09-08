"""核心数据模型定义"""
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from datetime import datetime
import uuid


@dataclass
class ToolCall:
    """工具调用数据结构"""
    tool_name: str
    parameters: Dict[str, Any]
    result: Optional[str] = None
    success: bool = True
    error_message: Optional[str] = None
    duration: float = 0.0


@dataclass
class ExecutionStep:
    """执行步骤数据结构"""
    step_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    step_number: int = 0
    timestamp: datetime = field(default_factory=datetime.now)
    
    # ReAct三个阶段
    thought: str = ""
    action: Optional[ToolCall] = None
    observation: str = ""
    
    # 性能指标
    duration: float = 0.0
    tokens_used: int = 0
    
    # 状态信息
    agent_state: Dict[str, Any] = field(default_factory=dict)
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionTrace:
    """完整执行轨迹数据结构"""
    trace_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    task: str = ""
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    
    # 执行步骤
    steps: List[ExecutionStep] = field(default_factory=list)
    
    # 最终结果
    final_result: str = ""
    success: bool = False
    
    # 统计信息
    total_duration: float = 0.0
    total_tokens: int = 0
    total_steps: int = 0
    
    # 元数据
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentState:
    """Agent状态管理"""
    current_task: str = ""
    memory_context: List[str] = field(default_factory=list)
    available_tools: List[str] = field(default_factory=list)
    execution_history: List[str] = field(default_factory=list)
    
    # 状态标志
    is_running: bool = False
    current_step: int = 0
    max_steps: int = 10
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "current_task": self.current_task,
            "memory_context": self.memory_context[-5:],  # 只保留最近5条
            "available_tools": self.available_tools,
            "execution_history": self.execution_history[-3:],  # 只保留最近3条
            "is_running": self.is_running,
            "current_step": self.current_step,
            "max_steps": self.max_steps
        }
