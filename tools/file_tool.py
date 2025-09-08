"""文件操作工具实现"""
import os
from typing import Dict, Any
from .base_tool import BaseTool, ToolResult


class FileTool(BaseTool):
    """文件操作工具"""
    
    def __init__(self, allowed_dirs: list = None):
        super().__init__(
            name="file_operations",
            description="执行文件操作，包括读取、写入、列出目录等"
        )
        # 安全限制：只允许在指定目录下操作
        self.allowed_dirs = allowed_dirs or ["./data", "./examples", "./logs", "./"]
    
    def get_parameters(self) -> Dict[str, Any]:
        """获取参数定义"""
        return {
            "operation": {
                "type": "string",
                "description": "操作类型: read, write, list, exists",
                "required": True
            },
            "path": {
                "type": "string",
                "description": "文件或目录路径",
                "required": True
            },
            "content": {
                "type": "string",
                "description": "写入的内容（仅write操作需要）",
                "required": False
            }
        }
    
    def execute(self, **kwargs) -> ToolResult:
        """执行文件操作"""
        self._increment_usage()
        
        operation = kwargs.get("operation", "")
        path = kwargs.get("path", "")
        content = kwargs.get("content", "")
        
        if not operation or not path:
            return ToolResult(
                success=False,
                result="",
                error_message="操作类型和路径不能为空"
            )
        
        # 安全检查
        if not self._is_safe_path(path):
            return ToolResult(
                success=False,
                result="",
                error_message=f"不允许访问路径: {path}"
            )
        
        try:
            if operation == "read":
                return self._read_file(path)
            elif operation == "write":
                return self._write_file(path, content)
            elif operation == "list":
                return self._list_directory(path)
            elif operation == "exists":
                return self._check_exists(path)
            else:
                return ToolResult(
                    success=False,
                    result="",
                    error_message=f"不支持的操作类型: {operation}"
                )
                
        except Exception as e:
            return ToolResult(
                success=False,
                result="",
                error_message=f"文件操作发生错误: {str(e)}"
            )
    
    def _is_safe_path(self, path: str) -> bool:
        """检查路径是否安全"""
        # 规范化路径
        normalized_path = os.path.normpath(path)
        
        # 检查是否在允许的目录下
        for allowed_dir in self.allowed_dirs:
            allowed_abs = os.path.abspath(allowed_dir)
            path_abs = os.path.abspath(normalized_path)
            
            if path_abs.startswith(allowed_abs):
                return True
        
        return False
    
    def _read_file(self, path: str) -> ToolResult:
        """读取文件"""
        if not os.path.exists(path):
            return ToolResult(
                success=False,
                result="",
                error_message=f"文件不存在: {path}"
            )
        
        if not os.path.isfile(path):
            return ToolResult(
                success=False,
                result="",
                error_message=f"路径不是文件: {path}"
            )
        
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        result_text = f"文件路径: {path}\n"
        result_text += f"文件大小: {len(content)} 字符\n\n"
        result_text += "文件内容:\n"
        result_text += content
        
        return ToolResult(
            success=True,
            result=result_text,
            metadata={
                "path": path,
                "size": len(content),
                "operation": "read"
            }
        )
    
    def _write_file(self, path: str, content: str) -> ToolResult:
        """写入文件"""
        # 确保目录存在
        directory = os.path.dirname(path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        result_text = f"文件写入成功\n"
        result_text += f"路径: {path}\n"
        result_text += f"内容长度: {len(content)} 字符"
        
        return ToolResult(
            success=True,
            result=result_text,
            metadata={
                "path": path,
                "content_length": len(content),
                "operation": "write"
            }
        )
    
    def _list_directory(self, path: str) -> ToolResult:
        """列出目录内容"""
        if not os.path.exists(path):
            return ToolResult(
                success=False,
                result="",
                error_message=f"目录不存在: {path}"
            )
        
        if not os.path.isdir(path):
            return ToolResult(
                success=False,
                result="",
                error_message=f"路径不是目录: {path}"
            )
        
        items = os.listdir(path)
        items.sort()
        
        result_text = f"目录: {path}\n"
        result_text += f"包含 {len(items)} 个项目:\n\n"
        
        for item in items:
            item_path = os.path.join(path, item)
            if os.path.isdir(item_path):
                result_text += f"[目录] {item}/\n"
            else:
                size = os.path.getsize(item_path)
                result_text += f"[文件] {item} ({size} bytes)\n"
        
        return ToolResult(
            success=True,
            result=result_text,
            metadata={
                "path": path,
                "item_count": len(items),
                "operation": "list"
            }
        )
    
    def _check_exists(self, path: str) -> ToolResult:
        """检查文件或目录是否存在"""
        exists = os.path.exists(path)
        
        result_text = f"路径: {path}\n"
        result_text += f"存在: {'是' if exists else '否'}\n"
        
        if exists:
            if os.path.isfile(path):
                size = os.path.getsize(path)
                result_text += f"类型: 文件\n"
                result_text += f"大小: {size} bytes"
            elif os.path.isdir(path):
                items = len(os.listdir(path))
                result_text += f"类型: 目录\n"
                result_text += f"包含项目: {items} 个"
        
        return ToolResult(
            success=True,
            result=result_text,
            metadata={
                "path": path,
                "exists": exists,
                "operation": "exists"
            }
        )
