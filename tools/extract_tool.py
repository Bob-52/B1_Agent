"""数据提取工具实现"""
import re
from typing import Dict, Any, List
from .base_tool import BaseTool, ToolResult


class ExtractTool(BaseTool):
    """数据提取工具"""
    
    def __init__(self):
        super().__init__(
            name="extract_data",
            description="从文本中提取特定类型的数据，如数字、日期、人名等"
        )
    
    def get_parameters(self) -> Dict[str, Any]:
        """获取参数定义"""
        return {
            "text": {
                "type": "string",
                "description": "需要提取数据的文本内容",
                "required": True
            },
            "data_type": {
                "type": "string",
                "description": "要提取的数据类型：numbers, years, population, area, percentage等",
                "required": True
            }
        }
    
    def execute(self, **kwargs) -> ToolResult:
        """执行数据提取"""
        self._increment_usage()
        
        text = kwargs.get("text", "")
        data_type = kwargs.get("data_type", "numbers")
        
        if not text:
            return ToolResult(
                success=False,
                result="",
                error_message="提取文本不能为空"
            )
        
        try:
            extracted_data = self._extract_data(text, data_type)
            
            if extracted_data:
                result_text = f"数据提取结果 (类型: {data_type}):\n\n"
                for i, item in enumerate(extracted_data, 1):
                    result_text += f"{i}. {item}\n"
                
                result_text += f"\n共提取到 {len(extracted_data)} 个数据项"
                
                return ToolResult(
                    success=True,
                    result=result_text,
                    metadata={
                        "data_type": data_type,
                        "extracted_count": len(extracted_data),
                        "extracted_items": extracted_data
                    }
                )
            else:
                return ToolResult(
                    success=False,
                    result="",
                    error_message=f"未找到类型为 {data_type} 的数据"
                )
            
        except Exception as e:
            return ToolResult(
                success=False,
                result="",
                error_message=f"数据提取过程中发生错误: {str(e)}"
            )
    
    def _extract_data(self, text: str, data_type: str) -> List[str]:
        """根据数据类型提取相应数据"""
        
        if data_type.lower() in ["numbers", "数字"]:
            return self._extract_numbers(text)
        
        elif data_type.lower() in ["years", "年份"]:
            return self._extract_years(text)
        
        elif data_type.lower() in ["population", "人口"]:
            return self._extract_population(text)
        
        elif data_type.lower() in ["area", "面积"]:
            return self._extract_area(text)
        
        elif data_type.lower() in ["percentage", "百分比"]:
            return self._extract_percentages(text)
        
        else:
            # 通用数字提取
            return self._extract_numbers(text)
    
    def _extract_numbers(self, text: str) -> List[str]:
        """提取所有数字"""
        # 匹配整数和小数
        numbers = re.findall(r'\d+\.?\d*', text)
        return [f"数字: {num}" for num in numbers if num]
    
    def _extract_years(self, text: str) -> List[str]:
        """提取年份信息"""
        years = []
        
        # 匹配四位数年份
        year_patterns = [
            r'(\d{4})年',
            r'(\d{4})\s*年',
            r'于(\d{4})年',
            r'在(\d{4})年',
            r'(\d{4})年底',
            r'(\d{4})年初'
        ]
        
        for pattern in year_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                years.append(f"年份: {match}年")
        
        # 去重
        return list(set(years))
    
    def _extract_population(self, text: str) -> List[str]:
        """提取人口数据"""
        population_data = []
        
        # 匹配人口相关数字
        patterns = [
            r'(\d+\.?\d*)万人',
            r'(\d+\.?\d*)亿人',
            r'人口.*?(\d+\.?\d*)万',
            r'常住人口.*?(\d+\.?\d*)万',
            r'总人口.*?(\d+\.?\d*)万'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if '万' in pattern:
                    population_data.append(f"人口: {match}万人 (约{float(match)*10000:.0f}人)")
                elif '亿' in pattern:
                    population_data.append(f"人口: {match}亿人 (约{float(match)*100000000:.0f}人)")
        
        return population_data
    
    def _extract_area(self, text: str) -> List[str]:
        """提取面积数据"""
        area_data = []
        
        patterns = [
            r'(\d+\.?\d*)\s*平方公里',
            r'面积.*?(\d+\.?\d*)\s*平方公里',
            r'总面积.*?(\d+\.?\d*)\s*平方公里'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                area_data.append(f"面积: {match}平方公里")
        
        return area_data
    
    def _extract_percentages(self, text: str) -> List[str]:
        """提取百分比数据"""
        percentages = re.findall(r'(\d+\.?\d*)%', text)
        return [f"百分比: {p}%" for p in percentages]
