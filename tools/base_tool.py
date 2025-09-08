"""基础工具抽象类"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List
from dataclasses import dataclass


@dataclass
class ToolResult:
    """工具执行结果"""
    success: bool
    result: str
    error_message: str = ""
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class BaseTool(ABC):
    """工具基类"""
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.usage_count = 0
    
    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        """执行工具操作"""
        pass
    
    @abstractmethod
    def get_parameters(self) -> Dict[str, Any]:
        """获取工具参数定义"""
        pass
    
    def validate_parameters(self, parameters: Dict[str, Any]) -> bool:
        """验证参数有效性"""
        required_params = self.get_parameters()
        for param_name, param_info in required_params.items():
            if param_info.get('required', False) and param_name not in parameters:
                return False
        return True
    
    def get_usage_info(self) -> Dict[str, Any]:
        """获取工具使用信息"""
        return {
            "name": self.name,
            "description": self.description,
            "usage_count": self.usage_count,
            "parameters": self.get_parameters()
        }
    
    def _increment_usage(self):
        """增加使用计数"""
        self.usage_count += 1
