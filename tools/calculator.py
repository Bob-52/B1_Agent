"""计算器工具实现"""
import math
import re
from typing import Dict, Any
from .base_tool import BaseTool, ToolResult


class Calculator(BaseTool):
    """数学计算工具"""
    
    def __init__(self):
        super().__init__(
            name="calculator",
            description="执行数学计算，支持基础运算、三角函数、对数等"
        )
    
    def get_parameters(self) -> Dict[str, Any]:
        """获取参数定义"""
        return {
            "expression": {
                "type": "string",
                "description": "要计算的数学表达式",
                "required": True
            }
        }
    
    def execute(self, **kwargs) -> ToolResult:
        """执行计算操作"""
        self._increment_usage()
        
        expression = kwargs.get("expression", "")
        
        if not expression:
            return ToolResult(
                success=False,
                result="",
                error_message="计算表达式不能为空"
            )
        
        try:
            # 安全的数学表达式计算
            result = self._safe_eval(expression)
            
            result_text = f"计算表达式: {expression}\n"
            result_text += f"计算结果: {result}"
            
            return ToolResult(
                success=True,
                result=result_text,
                metadata={
                    "expression": expression,
                    "result": result,
                    "calculation_type": self._get_calculation_type(expression)
                }
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                result="",
                error_message=f"计算过程中发生错误: {str(e)}"
            )
    
    def _safe_eval(self, expression: str) -> float:
        """安全的表达式计算"""
        # 预处理表达式
        cleaned_expr = expression.lower().strip()
        
        # 替换幂运算符
        cleaned_expr = cleaned_expr.replace('^', '**')
        
        # 替换数学函数和常数
        cleaned_expr = self._replace_math_functions(cleaned_expr)
        
        # 清理表达式，允许数学函数和常数
        # 保留数字、运算符、括号、数学函数名、pi、e
        cleaned_expr = re.sub(r'[^0-9+\-*/.()epsincotaglqrtbxfmh\s]', '', cleaned_expr)
        
        # 使用受限的命名空间进行计算
        allowed_names = {
            "__builtins__": {},
            "abs": abs, "round": round, "min": min, "max": max,
            "sum": sum, "pow": pow,
            "sin": math.sin, "cos": math.cos, "tan": math.tan,
            "asin": math.asin, "acos": math.acos, "atan": math.atan,
            "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
            "log": math.log, "log10": math.log10, "log2": math.log2,
            "exp": math.exp, "sqrt": math.sqrt,
            "pi": math.pi, "e": math.e,
            "ceil": math.ceil, "floor": math.floor,
            "degrees": math.degrees, "radians": math.radians
        }
        
        # 计算结果
        result = eval(cleaned_expr, allowed_names)
        
        # 处理结果格式
        if isinstance(result, float) and result.is_integer():
            return int(result)
        elif isinstance(result, float):
            return round(result, 10)  # 限制小数位数
        
        return result
    
    def _replace_math_functions(self, expression: str) -> str:
        """替换数学函数名称"""
        # 常见的数学函数映射
        function_map = {
            'sin': 'sin',
            'cos': 'cos', 
            'tan': 'tan',
            'sqrt': 'sqrt',
            'log': 'log',
            'ln': 'log',
            'exp': 'exp',
            'abs': 'abs',
            'pi': 'pi',
            'e': 'e'
        }
        
        result = expression
        for old_name, new_name in function_map.items():
            result = re.sub(rf'\b{old_name}\b', new_name, result)
        
        return result
    
    def _get_calculation_type(self, expression: str) -> str:
        """识别计算类型"""
        expression = expression.lower()
        
        if any(func in expression for func in ['sin', 'cos', 'tan']):
            return "trigonometric"
        elif any(func in expression for func in ['log', 'ln', 'exp']):
            return "logarithmic"
        elif 'sqrt' in expression or '**' in expression or '^' in expression:
            return "exponential"
        elif any(op in expression for op in ['+', '-', '*', '/']):
            return "arithmetic"
        else:
            return "basic"
