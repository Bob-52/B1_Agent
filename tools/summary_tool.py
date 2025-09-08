"""信息总结工具实现"""
from typing import Dict, Any
from .base_tool import BaseTool, ToolResult


class SummaryTool(BaseTool):
    """信息总结工具"""
    
    def __init__(self):
        super().__init__(
            name="summarize",
            description="对获得的信息进行总结和分析，提供结构化的回答"
        )
    
    def get_parameters(self) -> Dict[str, Any]:
        """获取参数定义"""
        return {
            "content": {
                "type": "string",
                "description": "需要总结的内容或信息",
                "required": True
            },
            "focus": {
                "type": "string", 
                "description": "总结的重点方向（如：定义、应用、特点等）",
                "required": False
            }
        }
    
    def execute(self, **kwargs) -> ToolResult:
        """执行信息总结"""
        self._increment_usage()
        
        content = kwargs.get("content", "")
        focus = kwargs.get("focus", "综合")
        
        if not content:
            return ToolResult(
                success=False,
                result="",
                error_message="总结内容不能为空"
            )
        
        try:
            # 智能总结逻辑
            summary = self._generate_summary(content, focus)
            
            result_text = f"信息总结 (重点: {focus}):\n\n"
            result_text += summary
            
            return ToolResult(
                success=True,
                result=result_text,
                metadata={
                    "content_length": len(content),
                    "summary_length": len(summary),
                    "focus": focus,
                    "compression_ratio": len(summary) / len(content) if content else 0
                }
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                result="",
                error_message=f"总结过程中发生错误: {str(e)}"
            )
    
    def _generate_summary(self, content: str, focus: str) -> str:
        """生成智能总结"""
        # 基于关键词的智能总结逻辑
        content_lower = content.lower()
        
        # 提取关键信息
        key_points = []
        
        # Python相关信息提取
        if "python" in content_lower:
            key_points.extend(self._extract_python_info(content))
        
        # 机器学习相关信息提取
        if "机器学习" in content or "machine learning" in content_lower:
            key_points.extend(self._extract_ml_info(content))
        
        # 人工智能相关信息提取
        if "人工智能" in content or "artificial intelligence" in content_lower:
            key_points.extend(self._extract_ai_info(content))
        
        # 如果没有专门的提取逻辑，使用通用提取
        if not key_points:
            key_points = self._extract_general_info(content)
        
        # 生成结构化总结
        if focus == "定义":
            return self._format_definition_summary(key_points)
        elif focus == "应用":
            return self._format_application_summary(key_points)
        elif focus == "特点":
            return self._format_features_summary(key_points)
        else:
            return self._format_comprehensive_summary(key_points)
    
    def _extract_python_info(self, content: str) -> list:
        """提取Python相关信息"""
        points = []
        
        if "解释型" in content:
            points.append("语言类型：解释型、面向对象的高级编程语言")
        
        if "guido van rossum" in content.lower():
            points.append("创始人：由Guido van Rossum于1989年发明")
        
        if "语法" in content:
            points.append("语法特点：简洁清晰，强制使用空白符缩进")
        
        if "web开发" in content or "django" in content.lower() or "flask" in content.lower():
            points.append("Web开发：支持Django、Flask等框架")
        
        if "数据分析" in content or "pandas" in content.lower() or "numpy" in content.lower():
            points.append("数据科学：拥有Pandas、NumPy等强大的数据处理库")
        
        if "人工智能" in content or "tensorflow" in content.lower() or "pytorch" in content.lower():
            points.append("AI/ML：TensorFlow、PyTorch等机器学习框架的首选语言")
        
        if "跨平台" in content:
            points.append("兼容性：跨平台支持，开源免费")
        
        return points
    
    def _extract_ml_info(self, content: str) -> list:
        """提取机器学习相关信息"""
        points = []
        
        if "人工智能" in content and "分支" in content:
            points.append("定义：机器学习是人工智能的一个重要分支")
        
        if "监督学习" in content or "无监督学习" in content or "强化学习" in content:
            points.append("类型：包括监督学习、无监督学习、强化学习")
        
        if "算法" in content:
            points.append("算法：线性回归、决策树、神经网络、支持向量机等")
        
        if "应用" in content:
            points.append("应用：图像识别、自然语言处理、推荐系统、金融风控等")
        
        return points
    
    def _extract_ai_info(self, content: str) -> list:
        """提取人工智能相关信息"""
        points = []
        
        if "模拟" in content and "智能" in content:
            points.append("定义：模拟、延伸和扩展人的智能的技术科学")
        
        if "1956" in content or "达特茅斯" in content:
            points.append("历史：1956年达特茅斯会议标志着AI的诞生")
        
        if "深度学习" in content:
            points.append("发展：近年来深度学习推动AI新一轮发展")
        
        return points
    
    def _extract_general_info(self, content: str) -> list:
        """提取通用信息"""
        # 简单的关键词提取
        sentences = content.split('。')
        key_sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
        return key_sentences[:5]  # 返回前5个关键句子
    
    def _format_comprehensive_summary(self, key_points: list) -> str:
        """格式化综合总结"""
        if not key_points:
            return "总结：未能提取到关键信息。"
        
        summary = "## 信息总结\n\n"
        
        for i, point in enumerate(key_points, 1):
            summary += f"{i}. {point}\n"
        
        summary += f"\n**共提取 {len(key_points)} 个关键信息点**"
        
        return summary
    
    def _format_definition_summary(self, key_points: list) -> str:
        """格式化定义总结"""
        definition_points = [p for p in key_points if any(keyword in p for keyword in ["定义", "是一种", "概念"])]
        
        if definition_points:
            return f"定义总结：{definition_points[0]}"
        else:
            return "定义总结：未找到明确定义信息。"
    
    def _format_application_summary(self, key_points: list) -> str:
        """格式化应用总结"""
        app_points = [p for p in key_points if any(keyword in p for keyword in ["应用", "用于", "领域"])]
        
        if app_points:
            return f"应用总结：{'; '.join(app_points)}"
        else:
            return "应用总结：未找到应用信息。"
    
    def _format_features_summary(self, key_points: list) -> str:
        """格式化特点总结"""
        feature_points = [p for p in key_points if any(keyword in p for keyword in ["特点", "特色", "优势"])]
        
        if feature_points:
            return f"特点总结：{'; '.join(feature_points)}"
        else:
            return "特点总结：未找到特点信息。"
