"""工具管理器实现"""
import time
from typing import Dict, List, Any, Optional
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools import BaseTool, SearchTool, Calculator, FileTool, SummaryTool, ExtractTool
from tools.web_search_tool import WebSearchTool
from .models import ToolCall


class ToolManager:
    """工具管理器"""
    
    def __init__(self, use_real_search: bool = True):
        self.tools: Dict[str, BaseTool] = {}
        self.use_real_search = use_real_search
        self._register_default_tools()
    
    def _register_default_tools(self) -> None:
        """注册默认工具"""
        # 根据配置选择搜索工具
        if self.use_real_search:
            # 获取配置
            from config import get_settings
            settings = get_settings()
            
            # 传递Tavily API配置
            search_config = {
                "tavily_api_key": settings.tavily_api_key
            }
            search_tool = WebSearchTool(search_config)
            print("使用Tavily Search真实网络搜索")
        else:
            search_tool = SearchTool()
            print("模拟搜索已禁用，请启用真实搜索")
        
        default_tools = [
            search_tool,
            Calculator(),
            FileTool(),
            SummaryTool(),
            ExtractTool()
        ]
        
        for tool in default_tools:
            self.register_tool(tool)
    
    def register_tool(self, tool: BaseTool) -> None:
        """注册工具"""
        self.tools[tool.name] = tool
    
    def get_tool(self, tool_name: str) -> Optional[BaseTool]:
        """获取工具"""
        return self.tools.get(tool_name)
    
    def get_available_tools(self) -> List[str]:
        """获取可用工具列表"""
        return list(self.tools.keys())
    
    def get_tool_descriptions(self) -> Dict[str, str]:
        """获取工具描述"""
        return {name: tool.description for name, tool in self.tools.items()}
    
    def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> ToolCall:
        """执行工具"""
        start_time = time.time()
        
        tool_call = ToolCall(
            tool_name=tool_name,
            parameters=parameters
        )
        
        try:
            tool = self.get_tool(tool_name)
            if not tool:
                tool_call.success = False
                tool_call.error_message = f"工具不存在: {tool_name}"
                return tool_call
            
            # 验证参数
            if not tool.validate_parameters(parameters):
                tool_call.success = False
                tool_call.error_message = f"工具参数验证失败: {tool_name}"
                return tool_call
            
            # 执行工具
            result = tool.execute(**parameters)
            
            tool_call.result = result.result
            tool_call.success = result.success
            tool_call.error_message = result.error_message
            
        except Exception as e:
            tool_call.success = False
            tool_call.error_message = f"工具执行异常: {str(e)}"
        
        finally:
            tool_call.duration = time.time() - start_time
        
        return tool_call
    
    def get_tool_usage_stats(self) -> Dict[str, Any]:
        """获取工具使用统计"""
        stats = {}
        total_usage = 0
        
        for name, tool in self.tools.items():
            usage_count = tool.usage_count
            stats[name] = {
                "usage_count": usage_count,
                "description": tool.description
            }
            total_usage += usage_count
        
        # 计算使用比例
        for name in stats:
            if total_usage > 0:
                stats[name]["usage_percentage"] = (
                    stats[name]["usage_count"] / total_usage * 100
                )
            else:
                stats[name]["usage_percentage"] = 0
        
        return {
            "total_usage": total_usage,
            "tool_stats": stats
        }
    
    def select_best_tool(self, task_description: str) -> Optional[str]:
        """基于任务描述选择最佳工具"""
        task_lower = task_description.lower()
        
        # 简单的关键词匹配策略
        tool_keywords = {
            "search": ["搜索", "查找", "search", "find", "查询", "信息"],
            "calculator": ["计算", "数学", "运算", "算", "math", "calculate"],
            "file_operations": ["文件", "读取", "写入", "保存", "目录", "file", "read", "write"],
            "summarize": ["总结", "归纳", "分析", "整理", "summary", "analyze"],
            "extract_data": ["提取", "抽取", "找出", "extract", "获取数据", "数字"]
        }
        
        best_tool = None
        max_matches = 0
        
        for tool_name, keywords in tool_keywords.items():
            matches = sum(1 for keyword in keywords if keyword in task_lower)
            if matches > max_matches:
                max_matches = matches
                best_tool = tool_name
        
        return best_tool if max_matches > 0 else None
    
    def get_tool_help(self, tool_name: str = None) -> str:
        """获取工具帮助信息"""
        if tool_name:
            tool = self.get_tool(tool_name)
            if not tool:
                return f"工具不存在: {tool_name}"
            
            help_text = f"工具: {tool.name}\n"
            help_text += f"描述: {tool.description}\n"
            help_text += f"使用次数: {tool.usage_count}\n\n"
            help_text += "参数:\n"
            
            for param_name, param_info in tool.get_parameters().items():
                required = "必需" if param_info.get("required", False) else "可选"
                param_type = param_info.get("type", "unknown")
                description = param_info.get("description", "无描述")
                
                help_text += f"  - {param_name} ({param_type}, {required}): {description}\n"
            
            return help_text
        
        else:
            # 返回所有工具的概览
            help_text = "可用工具列表:\n\n"
            
            for name, tool in self.tools.items():
                help_text += f"• {name}: {tool.description}\n"
                help_text += f"  使用次数: {tool.usage_count}\n\n"
            
            return help_text
