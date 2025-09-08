"""思维质量评估器"""
import re
import math
from typing import Dict, Any, List, Optional
from dataclasses import dataclass


@dataclass
class ThoughtQualityMetrics:
    """思维质量指标"""
    logical_coherence: float = 0.0      # 逻辑连贯性 (0-1)
    goal_alignment: float = 0.0         # 目标对齐度 (0-1)
    information_density: float = 0.0    # 信息密度 (0-1)
    decision_clarity: float = 0.0       # 决策清晰度 (0-1)
    overall_quality: float = 0.0        # 综合质量分数 (0-1)


class ThoughtQualityAssessor:
    """思维质量评估器"""
    
    def __init__(self):
        self.quality_history = []
        self.coherence_patterns = {
            'logical_connectors': ['因为', '所以', '由于', '因此', '然而', '但是', '而且', '并且'],
            'sequential_markers': ['首先', '然后', '接下来', '最后', '之后', '随后'],
            'causal_indicators': ['导致', '引起', '造成', '结果', '影响', '原因']
        }
        
        self.goal_keywords = {
            'action_oriented': ['需要', '应该', '将要', '计划', '执行', '调用'],
            'analysis_oriented': ['分析', '考虑', '评估', '检查', '验证'],
            'information_oriented': ['搜索', '查找', '获取', '收集', '了解']
        }
    
    def assess_step_quality(self, thought: str, task: str, context: List[str] = None) -> ThoughtQualityMetrics:
        """评估单步思维质量"""
        if not thought:
            return ThoughtQualityMetrics()
        
        context = context or []
        
        # 计算各项指标
        logical_coherence = self._assess_logical_coherence(thought, context)
        goal_alignment = self._assess_goal_alignment(thought, task)
        information_density = self._assess_information_density(thought)
        decision_clarity = self._assess_decision_clarity(thought)
        
        # 计算综合质量分数
        overall_quality = (
            logical_coherence * 0.4 +
            goal_alignment * 0.3 +
            information_density * 0.2 +
            decision_clarity * 0.1
        )
        
        metrics = ThoughtQualityMetrics(
            logical_coherence=logical_coherence,
            goal_alignment=goal_alignment,
            information_density=information_density,
            decision_clarity=decision_clarity,
            overall_quality=overall_quality
        )
        
        self.quality_history.append(metrics)
        return metrics
    
    def _assess_logical_coherence(self, thought: str, context: List[str]) -> float:
        """评估逻辑连贯性"""
        score = 0.0
        
        # 1. 检查逻辑连接词使用
        logical_connectors = sum(1 for connector in self.coherence_patterns['logical_connectors'] 
                               if connector in thought)
        if logical_connectors > 0:
            score += 0.3
        
        # 2. 检查顺序标记词
        sequential_markers = sum(1 for marker in self.coherence_patterns['sequential_markers'] 
                               if marker in thought)
        if sequential_markers > 0:
            score += 0.2
        
        # 3. 与前一步的连贯性
        if context:
            last_context = context[-1] if context else ""
            coherence_with_previous = self._calculate_text_similarity(thought, last_context)
            score += coherence_with_previous * 0.3
        
        # 4. 因果关系表达
        causal_indicators = sum(1 for indicator in self.coherence_patterns['causal_indicators'] 
                              if indicator in thought)
        if causal_indicators > 0:
            score += 0.2
        
        return min(1.0, score)
    
    def _assess_goal_alignment(self, thought: str, task: str) -> float:
        """评估目标对齐度"""
        thought_lower = thought.lower()
        task_lower = task.lower()
        
        # 1. 任务关键词重叠度
        task_words = set(task_lower.split())
        thought_words = set(thought_lower.split())
        overlap = len(task_words.intersection(thought_words))
        keyword_alignment = overlap / len(task_words) if task_words else 0
        
        # 2. 行动导向性评分
        action_score = 0.0
        for category, keywords in self.goal_keywords.items():
            if any(keyword in thought for keyword in keywords):
                action_score += 0.33
        
        # 3. 具体性评分（是否提到具体的工具或方法）
        specificity_score = 0.0
        specific_indicators = ['工具', '计算', '搜索', '文件', '使用', '调用']
        specificity_score = min(1.0, sum(1 for indicator in specific_indicators 
                                       if indicator in thought) / 3)
        
        return (keyword_alignment * 0.4 + action_score * 0.4 + specificity_score * 0.2)
    
    def _assess_information_density(self, thought: str) -> float:
        """评估信息密度"""
        if not thought:
            return 0.0
        
        words = thought.split()
        
        # 1. 具体信息指标（数字、具体名词等）
        concrete_info = len(re.findall(r'\d+|具体|明确|详细|准确|精确', thought))
        
        # 2. 技术术语密度
        technical_terms = len(re.findall(r'API|工具|算法|函数|参数|结果', thought))
        
        # 3. 信息类词汇
        info_words = len(re.findall(r'信息|数据|内容|结果|答案|资料', thought))
        
        # 计算密度分数
        total_info_elements = concrete_info + technical_terms + info_words
        density_score = min(1.0, total_info_elements / max(len(words), 1) * 10)
        
        return density_score
    
    def _assess_decision_clarity(self, thought: str) -> float:
        """评估决策清晰度"""
        clarity_indicators = {
            'decisive_language': ['需要', '应该', '将', '必须', '决定', '选择'],
            'uncertainty_language': ['可能', '也许', '或许', '大概', '似乎', '看起来'],
            'action_verbs': ['执行', '调用', '使用', '计算', '搜索', '分析']
        }
        
        decisive_count = sum(1 for word in clarity_indicators['decisive_language'] 
                           if word in thought)
        uncertainty_count = sum(1 for word in clarity_indicators['uncertainty_language'] 
                              if word in thought)
        action_count = sum(1 for word in clarity_indicators['action_verbs'] 
                         if word in thought)
        
        # 决策性语言越多越好，不确定性语言越少越好
        clarity_score = (decisive_count + action_count - uncertainty_count * 0.5) / max(len(thought.split()), 1) * 10
        
        return min(1.0, max(0.0, clarity_score))
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度（简化版）"""
        if not text1 or not text2:
            return 0.0
        
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
    
    def get_quality_trend(self, recent_steps: int = 5) -> Dict[str, Any]:
        """获取质量趋势"""
        if len(self.quality_history) < 2:
            return {"trend": "insufficient_data"}
        
        recent_metrics = self.quality_history[-recent_steps:]
        
        # 计算趋势
        recent_avg = sum(m.overall_quality for m in recent_metrics) / len(recent_metrics)
        overall_avg = sum(m.overall_quality for m in self.quality_history) / len(self.quality_history)
        
        trend = "improving" if recent_avg > overall_avg * 1.05 else \
                "declining" if recent_avg < overall_avg * 0.95 else "stable"
        
        return {
            "trend": trend,
            "recent_average": recent_avg,
            "overall_average": overall_avg,
            "quality_distribution": {
                "excellent": len([m for m in recent_metrics if m.overall_quality > 0.8]),
                "good": len([m for m in recent_metrics if 0.6 < m.overall_quality <= 0.8]),
                "poor": len([m for m in recent_metrics if m.overall_quality <= 0.6])
            }
        }
    
    def get_improvement_suggestions(self, current_quality: ThoughtQualityMetrics) -> List[str]:
        """获取改进建议"""
        suggestions = []
        
        if current_quality.logical_coherence < 0.6:
            suggestions.append("增强逻辑连贯性：使用更多逻辑连接词和因果关系表达")
        
        if current_quality.goal_alignment < 0.6:
            suggestions.append("提高目标对齐度：确保思考内容与任务目标紧密相关")
        
        if current_quality.information_density < 0.4:
            suggestions.append("增加信息密度：包含更多具体数据和技术细节")
        
        if current_quality.decision_clarity < 0.5:
            suggestions.append("提升决策清晰度：使用更明确的行动导向语言")
        
        if current_quality.overall_quality > 0.8:
            suggestions.append("质量优秀，保持当前推理模式")
        
        return suggestions
