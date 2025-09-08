"""Token效率与质量平衡器"""
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum


class TaskComplexity(Enum):
    """任务复杂度枚举"""
    SIMPLE = "simple"       # 单步任务，如基础计算
    MODERATE = "moderate"   # 中等复杂度，如搜索+计算
    COMPLEX = "complex"     # 高复杂度，如多步推理


@dataclass
class TokenBudget:
    """Token预算配置"""
    max_tokens_per_step: int = 200
    quality_threshold: float = 0.7
    efficiency_target: float = 0.8


class TokenEfficiencyBalancer:
    """Token效率与质量平衡器"""
    
    def __init__(self):
        # 不同复杂度任务的Token预算
        self.complexity_budgets = {
            TaskComplexity.SIMPLE: TokenBudget(max_tokens_per_step=150, quality_threshold=0.8, efficiency_target=0.9),
            TaskComplexity.MODERATE: TokenBudget(max_tokens_per_step=300, quality_threshold=0.7, efficiency_target=0.8),
            TaskComplexity.COMPLEX: TokenBudget(max_tokens_per_step=500, quality_threshold=0.6, efficiency_target=0.7)
        }
        
        self.token_usage_history = []
        self.quality_history = []
    
    def classify_task_complexity(self, task: str) -> TaskComplexity:
        """分类任务复杂度"""
        task_lower = task.lower()
        
        # 简单任务指标
        simple_indicators = ['计算', '加', '减', '乘', '除', '面积', '周长']
        simple_score = sum(1 for indicator in simple_indicators if indicator in task_lower)
        
        # 复杂任务指标
        complex_indicators = ['计划', '分析', '比较', '设计', '策略', '多步', '综合']
        complex_score = sum(1 for indicator in complex_indicators if indicator in task_lower)
        
        # 中等复杂度指标
        moderate_indicators = ['搜索', '然后', '并且', '同时', '接着']
        moderate_score = sum(1 for indicator in moderate_indicators if indicator in task_lower)
        
        # 判断复杂度
        if complex_score >= 2 or ('计划' in task_lower and moderate_score >= 2):
            return TaskComplexity.COMPLEX
        elif moderate_score >= 2 or (simple_score >= 1 and moderate_score >= 1):
            return TaskComplexity.MODERATE
        else:
            return TaskComplexity.SIMPLE
    
    def get_optimization_strategy(self, 
                                 task_complexity: TaskComplexity,
                                 current_step: int,
                                 tokens_used_so_far: int,
                                 current_quality: float,
                                 time_spent: float) -> Dict[str, Any]:
        """获取优化策略"""
        
        budget = self.complexity_budgets[task_complexity]
        total_budget = budget.max_tokens_per_step * 10  # 假设最多10步
        
        # 计算当前效率状态
        efficiency_status = self._analyze_efficiency_status(
            tokens_used_so_far, total_budget, current_step, current_quality, budget
        )
        
        # 生成优化建议
        strategy = {
            "mode": self._determine_execution_mode(efficiency_status, current_quality, budget),
            "token_limit": self._calculate_dynamic_token_limit(efficiency_status, budget),
            "quality_target": budget.quality_threshold,
            "suggestions": self._generate_optimization_suggestions(efficiency_status, current_quality)
        }
        
        return strategy
    
    def _analyze_efficiency_status(self, tokens_used: int, total_budget: int, 
                                  current_step: int, current_quality: float, 
                                  budget: TokenBudget) -> Dict[str, Any]:
        """分析效率状态"""
        
        # Token使用率
        token_usage_rate = tokens_used / total_budget if total_budget > 0 else 0
        step_progress_rate = current_step / 10  # 假设最多10步
        
        # 效率评估
        if token_usage_rate > step_progress_rate * 1.5:
            efficiency = "low"  # Token使用过快
        elif token_usage_rate < step_progress_rate * 0.5:
            efficiency = "high"  # Token使用节约
        else:
            efficiency = "normal"
        
        # 质量状态
        quality_status = "excellent" if current_quality > 0.8 else \
                        "good" if current_quality > budget.quality_threshold else "poor"
        
        return {
            "efficiency": efficiency,
            "quality_status": quality_status,
            "token_usage_rate": token_usage_rate,
            "step_progress_rate": step_progress_rate,
            "is_over_budget": token_usage_rate > 0.8,
            "quality_meets_threshold": current_quality >= budget.quality_threshold
        }
    
    def _determine_execution_mode(self, efficiency_status: Dict, 
                                 current_quality: float, budget: TokenBudget) -> str:
        """确定执行模式"""
        
        # 质量优先模式：质量不达标且Token预算充足
        if (current_quality < budget.quality_threshold and 
            not efficiency_status["is_over_budget"]):
            return "quality_priority"
        
        # 效率优先模式：质量已达标或Token预算紧张
        elif (current_quality >= budget.quality_threshold or 
              efficiency_status["is_over_budget"]):
            return "efficiency_priority"
        
        # 平衡模式：正常情况
        else:
            return "balanced"
    
    def _calculate_dynamic_token_limit(self, efficiency_status: Dict, budget: TokenBudget) -> int:
        """计算动态Token限制"""
        base_limit = budget.max_tokens_per_step
        
        if efficiency_status["efficiency"] == "low":
            # Token使用过快，降低限制
            return int(base_limit * 0.7)
        elif efficiency_status["efficiency"] == "high" and efficiency_status["quality_status"] == "poor":
            # Token节约但质量不佳，提高限制
            return int(base_limit * 1.3)
        else:
            return base_limit
    
    def _generate_optimization_suggestions(self, efficiency_status: Dict, 
                                         current_quality: float) -> List[str]:
        """生成优化建议"""
        suggestions = []
        
        # 基于效率状态的建议
        if efficiency_status["efficiency"] == "low":
            suggestions.append("Token使用过快，建议：简化思考表达，直接进入行动阶段")
            suggestions.append("避免重复性思考，专注于关键决策点")
        
        elif efficiency_status["efficiency"] == "high" and current_quality < 0.6:
            suggestions.append("Token使用节约但质量不佳，建议：增加推理深度")
            suggestions.append("提供更详细的分析和明确的行动计划")
        
        # 基于质量状态的建议
        if current_quality < 0.5:
            suggestions.append("思维质量较低，建议：增强逻辑连贯性和目标导向性")
        elif current_quality > 0.9:
            suggestions.append("思维质量优秀，可适当简化表达提高效率")
        
        return suggestions
    
    def get_efficiency_report(self) -> Dict[str, Any]:
        """获取效率报告"""
        if not self.token_usage_history:
            return {"status": "no_data"}
        
        recent_usage = self.token_usage_history[-10:]  # 最近10次
        recent_quality = self.quality_history[-10:]
        
        avg_tokens = sum(recent_usage) / len(recent_usage)
        avg_quality = sum(recent_quality) / len(recent_quality)
        
        # 计算效率分数
        efficiency_score = self._calculate_efficiency_score(avg_tokens, avg_quality)
        
        return {
            "average_tokens_per_execution": avg_tokens,
            "average_quality_score": avg_quality,
            "efficiency_score": efficiency_score,
            "optimization_level": self._get_optimization_level(efficiency_score),
            "recommendations": self._get_efficiency_recommendations(avg_tokens, avg_quality)
        }
    
    def _calculate_efficiency_score(self, avg_tokens: float, avg_quality: float) -> float:
        """计算效率分数"""
        # 理想情况：高质量 + 低Token消耗
        quality_normalized = avg_quality  # 已经是0-1
        token_efficiency = max(0, 1 - (avg_tokens - 200) / 800)  # 200-1000 tokens映射到1-0
        
        return (quality_normalized * 0.6 + token_efficiency * 0.4)
    
    def _get_optimization_level(self, efficiency_score: float) -> str:
        """获取优化级别"""
        if efficiency_score > 0.8:
            return "excellent"
        elif efficiency_score > 0.6:
            return "good"
        elif efficiency_score > 0.4:
            return "moderate"
        else:
            return "needs_improvement"
    
    def _get_efficiency_recommendations(self, avg_tokens: float, avg_quality: float) -> List[str]:
        """获取效率建议"""
        recommendations = []
        
        if avg_tokens > 600 and avg_quality > 0.8:
            recommendations.append("质量优秀但Token消耗较高，可尝试简化表达")
        elif avg_tokens < 200 and avg_quality < 0.6:
            recommendations.append("Token节约但质量不佳，需要增加推理深度")
        elif avg_quality < 0.5:
            recommendations.append("质量偏低，优先提升推理质量")
        elif avg_tokens > 800:
            recommendations.append("Token消耗过高，需要优化执行效率")
        else:
            recommendations.append("效率和质量平衡良好，保持当前策略")
        
        return recommendations
    
    def record_execution(self, tokens_used: int, quality_score: float) -> None:
        """记录执行数据"""
        self.token_usage_history.append(tokens_used)
        self.quality_history.append(quality_score)
        
        # 保持历史记录在合理范围内
        if len(self.token_usage_history) > 100:
            self.token_usage_history.pop(0)
        if len(self.quality_history) > 100:
            self.quality_history.pop(0)
