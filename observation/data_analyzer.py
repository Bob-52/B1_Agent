"""数据分析器 - 提供深度数据分析功能"""
import json
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from collections import defaultdict, Counter
import statistics
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import ExecutionTrace, ExecutionStep
from core.thought_quality_assessor import ThoughtQualityAssessor, ThoughtQualityMetrics
from observation.storage import TraceStorage


@dataclass
class CompletionQualityMetrics:
    """完成质量指标"""
    task_completion_rate: float = 0.0      # 任务完成率
    answer_accuracy: float = 0.0           # 答案准确性
    response_completeness: float = 0.0     # 回答完整性
    user_satisfaction: float = 0.0         # 用户满意度（模拟）
    overall_completion_quality: float = 0.0


@dataclass
class TokenEfficiencyMetrics:
    """Token使用效率指标"""
    tokens_per_task: float = 0.0           # 每任务Token数
    tokens_per_step: float = 0.0           # 每步骤Token数
    efficiency_ratio: float = 0.0          # 效率比（输出质量/Token消耗）
    waste_ratio: float = 0.0               # 浪费比率
    optimization_score: float = 0.0        # 优化分数


@dataclass
class TokenCostMetrics:
    """Token成本指标"""
    total_tokens: int = 0                  # 总Token数
    input_tokens: int = 0                  # 输入Token数
    output_tokens: int = 0                 # 输出Token数
    estimated_cost: float = 0.0            # 估计成本（美元）
    cost_per_task: float = 0.0             # 每任务成本
    daily_cost: float = 0.0                # 日成本


class DataAnalyzer:
    """数据分析器 - 提供全面的数据分析功能"""
    
    def __init__(self):
        self.storage = TraceStorage()
        self.quality_assessor = ThoughtQualityAssessor()
        
        # Token价格配置（Qwen-Plus价格，单位：美元/1K tokens）
        self.token_prices = {
            'input': 0.0008,   # 输入token价格
            'output': 0.002    # 输出token价格
        }
    
    def get_comprehensive_analysis(self, days: int = 30) -> Dict[str, Any]:
        """获取综合数据分析报告"""
        # 获取指定天数内的轨迹
        traces = self._get_recent_traces(days)
        
        if not traces:
            return {
                "status": "no_data",
                "message": f"过去{days}天内没有执行记录"
            }
        
        # 进行各维度分析
        thought_analysis = self._analyze_thought_quality_trends(traces)
        completion_analysis = self._analyze_completion_quality(traces)
        efficiency_analysis = self._analyze_token_efficiency(traces)
        cost_analysis = self._analyze_token_costs(traces)
        
        return {
            "analysis_period": f"{days}天",
            "total_executions": len(traces),
            "analysis_timestamp": datetime.now().isoformat(),
            "thought_quality": thought_analysis,
            "completion_quality": completion_analysis,
            "token_efficiency": efficiency_analysis,
            "token_costs": cost_analysis,
            "summary": self._generate_analysis_summary(
                thought_analysis, completion_analysis, 
                efficiency_analysis, cost_analysis
            )
        }
    
    def _get_recent_traces(self, days: int) -> List[ExecutionTrace]:
        """获取最近指定天数的执行轨迹"""
        try:
            conn = sqlite3.connect(self.storage.db_path)
            conn.row_factory = sqlite3.Row
            
            # 计算查询的开始日期（包含今天）
            if days == 1:
                # 对于1天，从今天开始
                since_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            else:
                since_date = datetime.now() - timedelta(days=days-1)
            
            cursor = conn.execute("""
                SELECT * FROM execution_traces 
                WHERE start_time >= ? 
                ORDER BY start_time DESC
            """, (since_date.isoformat(),))
            
            traces = []
            for row in cursor:
                trace = self.storage.load_trace(row['trace_id'])
                if trace:
                    traces.append(trace)
            
            conn.close()
            return traces
            
        except Exception as e:
            print(f"获取轨迹数据失败: {e}")
            return []
    
    def _analyze_thought_quality_trends(self, traces: List[ExecutionTrace]) -> Dict[str, Any]:
        """分析思维质量趋势"""
        if not traces:
            return {"status": "no_data"}
        
        daily_quality = defaultdict(list)
        overall_metrics = []
        
        for trace in traces:
            date_key = trace.start_time.date().isoformat()
            
            # 分析每个步骤的思维质量
            for step in trace.steps:
                if step.thought:
                    context = [s.thought for s in trace.steps[:step.step_number-1]]
                    quality = self.quality_assessor.assess_step_quality(
                        step.thought, trace.task, context
                    )
                    
                    daily_quality[date_key].append(quality.overall_quality)
                    overall_metrics.append(quality)
        
        # 计算趋势数据
        trend_data = []
        for date_str, qualities in sorted(daily_quality.items()):
            avg_quality = statistics.mean(qualities)
            trend_data.append({
                "date": date_str,
                "average_quality": round(avg_quality, 3),
                "sample_count": len(qualities)
            })
        
        # 计算总体统计
        if overall_metrics:
            coherence_scores = [m.logical_coherence for m in overall_metrics]
            alignment_scores = [m.goal_alignment for m in overall_metrics]
            density_scores = [m.information_density for m in overall_metrics]
            clarity_scores = [m.decision_clarity for m in overall_metrics]
            overall_scores = [m.overall_quality for m in overall_metrics]
            
            quality_distribution = {
                "excellent": len([s for s in overall_scores if s > 0.8]),
                "good": len([s for s in overall_scores if 0.6 < s <= 0.8]),
                "average": len([s for s in overall_scores if 0.4 < s <= 0.6]),
                "poor": len([s for s in overall_scores if s <= 0.4])
            }
            
            return {
                "trend_data": trend_data,
                "overall_statistics": {
                    "average_coherence": round(statistics.mean(coherence_scores), 3),
                    "average_alignment": round(statistics.mean(alignment_scores), 3),
                    "average_density": round(statistics.mean(density_scores), 3),
                    "average_clarity": round(statistics.mean(clarity_scores), 3),
                    "average_overall": round(statistics.mean(overall_scores), 3),
                    "quality_distribution": quality_distribution
                },
                "improvement_trend": self._calculate_improvement_trend(trend_data),
                "recommendations": self._generate_quality_recommendations(overall_metrics)
            }
        
        return {"status": "no_data"}
    
    def _analyze_completion_quality(self, traces: List[ExecutionTrace]) -> Dict[str, Any]:
        """分析完成质量"""
        if not traces:
            return {"status": "no_data"}
        
        completion_metrics = []
        daily_completion = defaultdict(list)
        
        for trace in traces:
            date_key = trace.start_time.date().isoformat()
            
            # 计算完成质量指标
            metrics = self._calculate_completion_metrics(trace)
            completion_metrics.append(metrics)
            daily_completion[date_key].append(metrics.overall_completion_quality)
        
        # 计算趋势数据
        trend_data = []
        for date_str, qualities in sorted(daily_completion.items()):
            avg_quality = statistics.mean(qualities)
            trend_data.append({
                "date": date_str,
                "completion_rate": round(avg_quality, 3),
                "task_count": len(qualities)
            })
        
        # 总体统计
        if completion_metrics:
            completion_rates = [m.task_completion_rate for m in completion_metrics]
            accuracy_scores = [m.answer_accuracy for m in completion_metrics]
            completeness_scores = [m.response_completeness for m in completion_metrics]
            
            return {
                "trend_data": trend_data,
                "overall_statistics": {
                    "average_completion_rate": round(statistics.mean(completion_rates), 3),
                    "average_accuracy": round(statistics.mean(accuracy_scores), 3),
                    "average_completeness": round(statistics.mean(completeness_scores), 3),
                    "success_rate": len([t for t in traces if t.success]) / len(traces),
                    "total_tasks": len(traces),
                    "successful_tasks": len([t for t in traces if t.success])
                },
                "task_type_analysis": self._analyze_task_types(traces),
                "failure_analysis": self._analyze_failures(traces)
            }
        
        return {"status": "no_data"}
    
    def _analyze_token_efficiency(self, traces: List[ExecutionTrace]) -> Dict[str, Any]:
        """分析Token使用效率"""
        if not traces:
            return {"status": "no_data"}
        
        efficiency_metrics = []
        daily_efficiency = defaultdict(list)
        
        for trace in traces:
            date_key = trace.start_time.date().isoformat()
            
            # 计算效率指标
            metrics = self._calculate_efficiency_metrics(trace)
            efficiency_metrics.append(metrics)
            daily_efficiency[date_key].append(metrics.efficiency_ratio)
        
        # 计算趋势数据
        trend_data = []
        for date_str, efficiencies in sorted(daily_efficiency.items()):
            avg_efficiency = statistics.mean(efficiencies)
            trend_data.append({
                "date": date_str,
                "efficiency_ratio": round(avg_efficiency, 3),
                "task_count": len(efficiencies)
            })
        
        # 总体统计
        if efficiency_metrics:
            tokens_per_task = [m.tokens_per_task for m in efficiency_metrics]
            tokens_per_step = [m.tokens_per_step for m in efficiency_metrics]
            efficiency_ratios = [m.efficiency_ratio for m in efficiency_metrics]
            
            return {
                "trend_data": trend_data,
                "overall_statistics": {
                    "average_tokens_per_task": round(statistics.mean(tokens_per_task), 1),
                    "average_tokens_per_step": round(statistics.mean(tokens_per_step), 1),
                    "average_efficiency_ratio": round(statistics.mean(efficiency_ratios), 3),
                    "efficiency_distribution": self._calculate_efficiency_distribution(efficiency_ratios),
                    "optimization_opportunities": self._identify_optimization_opportunities(efficiency_metrics)
                },
                "efficiency_recommendations": self._generate_efficiency_recommendations(efficiency_metrics)
            }
        
        return {"status": "no_data"}
    
    def _analyze_token_costs(self, traces: List[ExecutionTrace]) -> Dict[str, Any]:
        """分析Token成本"""
        if not traces:
            return {"status": "no_data"}
        
        cost_metrics = []
        daily_costs = defaultdict(float)
        
        for trace in traces:
            date_key = trace.start_time.date().isoformat()
            
            # 计算成本指标
            metrics = self._calculate_cost_metrics(trace)
            cost_metrics.append(metrics)
            daily_costs[date_key] += metrics.estimated_cost
        
        # 计算趋势数据
        trend_data = []
        for date_str, cost in sorted(daily_costs.items()):
            trend_data.append({
                "date": date_str,
                "daily_cost": round(cost, 4),
                "daily_cost_usd": f"${cost:.4f}"
            })
        
        # 总体统计
        if cost_metrics:
            total_costs = [m.estimated_cost for m in cost_metrics]
            total_tokens = [m.total_tokens for m in cost_metrics]
            
            total_cost = sum(total_costs)
            total_token_count = sum(total_tokens)
            
            return {
                "trend_data": trend_data,
                "overall_statistics": {
                    "total_cost": round(total_cost, 4),
                    "total_cost_usd": f"${total_cost:.4f}",
                    "average_cost_per_task": round(statistics.mean(total_costs), 4),
                    "total_tokens_used": total_token_count,
                    "average_tokens_per_task": round(statistics.mean(total_tokens), 1),
                    "cost_per_1k_tokens": round((total_cost / total_token_count * 1000) if total_token_count > 0 else 0, 4)
                },
                "cost_breakdown": self._calculate_cost_breakdown(cost_metrics),
                "cost_optimization": self._generate_cost_optimization_suggestions(cost_metrics)
            }
        
        return {"status": "no_data"}
    
    def _calculate_completion_metrics(self, trace: ExecutionTrace) -> CompletionQualityMetrics:
        """计算单个轨迹的完成质量指标"""
        # 任务完成率
        task_completion_rate = 1.0 if trace.success else 0.0
        
        # 答案准确性（基于启发式规则）
        answer_accuracy = self._estimate_answer_accuracy(trace)
        
        # 回答完整性
        response_completeness = self._calculate_response_completeness(trace)
        
        # 用户满意度（模拟，基于完成率和质量）
        user_satisfaction = (task_completion_rate * 0.4 + 
                           answer_accuracy * 0.4 + 
                           response_completeness * 0.2)
        
        # 综合完成质量
        overall_completion_quality = (
            task_completion_rate * 0.3 +
            answer_accuracy * 0.3 +
            response_completeness * 0.2 +
            user_satisfaction * 0.2
        )
        
        return CompletionQualityMetrics(
            task_completion_rate=task_completion_rate,
            answer_accuracy=answer_accuracy,
            response_completeness=response_completeness,
            user_satisfaction=user_satisfaction,
            overall_completion_quality=overall_completion_quality
        )
    
    def _calculate_efficiency_metrics(self, trace: ExecutionTrace) -> TokenEfficiencyMetrics:
        """计算Token使用效率指标"""
        total_tokens = trace.total_tokens if trace.total_tokens > 0 else sum(step.tokens_used for step in trace.steps)
        total_steps = len(trace.steps)
        
        # 每任务Token数
        tokens_per_task = total_tokens
        
        # 每步骤Token数
        tokens_per_step = total_tokens / total_steps if total_steps > 0 else 0
        
        # 效率比（质量/Token消耗）
        quality_score = self._estimate_overall_quality(trace)
        efficiency_ratio = (quality_score / (total_tokens / 1000)) if total_tokens > 0 else 0
        
        # 浪费比率（基于重复步骤和错误）
        waste_ratio = self._calculate_waste_ratio(trace)
        
        # 优化分数
        optimization_score = max(0, min(1, efficiency_ratio * (1 - waste_ratio)))
        
        return TokenEfficiencyMetrics(
            tokens_per_task=tokens_per_task,
            tokens_per_step=tokens_per_step,
            efficiency_ratio=efficiency_ratio,
            waste_ratio=waste_ratio,
            optimization_score=optimization_score
        )
    
    def _calculate_cost_metrics(self, trace: ExecutionTrace) -> TokenCostMetrics:
        """计算Token成本指标"""
        total_tokens = trace.total_tokens if trace.total_tokens > 0 else sum(step.tokens_used for step in trace.steps)
        
        # 估算输入输出Token分配（假设输入:输出 = 3:1）
        input_tokens = int(total_tokens * 0.75)
        output_tokens = int(total_tokens * 0.25)
        
        # 计算成本
        input_cost = (input_tokens / 1000) * self.token_prices['input']
        output_cost = (output_tokens / 1000) * self.token_prices['output']
        estimated_cost = input_cost + output_cost
        
        return TokenCostMetrics(
            total_tokens=total_tokens,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            estimated_cost=estimated_cost,
            cost_per_task=estimated_cost,
            daily_cost=estimated_cost  # 单个任务的日成本就是其本身成本
        )
    
    def _estimate_answer_accuracy(self, trace: ExecutionTrace) -> float:
        """估算答案准确性"""
        if not trace.success:
            return 0.0
        
        # 基于启发式规则评估准确性
        accuracy_score = 0.7  # 基础分数
        
        # 如果包含数值计算且成功，提高准确性
        if any(step.action and step.action.tool_name == "calculator" and step.action.success 
               for step in trace.steps):
            accuracy_score += 0.2
        
        # 如果包含搜索且成功，提高准确性
        if any(step.action and step.action.tool_name in ["web_search", "search"] and step.action.success 
               for step in trace.steps):
            accuracy_score += 0.1
        
        return min(1.0, accuracy_score)
    
    def _calculate_response_completeness(self, trace: ExecutionTrace) -> float:
        """计算回答完整性"""
        if not trace.final_result:
            return 0.0
        
        # 基于最终结果长度和内容质量评估完整性
        result_length = len(trace.final_result)
        
        if result_length < 20:
            return 0.3
        elif result_length < 50:
            return 0.6
        elif result_length < 100:
            return 0.8
        else:
            return 1.0
    
    def _estimate_overall_quality(self, trace: ExecutionTrace) -> float:
        """估算总体质量"""
        if not trace.steps:
            return 0.0
        
        # 基于成功率、步骤质量等因素
        success_factor = 1.0 if trace.success else 0.3
        step_quality = min(1.0, len(trace.steps) / 5)  # 适当的步骤数
        
        return success_factor * step_quality
    
    def _calculate_waste_ratio(self, trace: ExecutionTrace) -> float:
        """计算浪费比率"""
        if not trace.steps:
            return 0.0
        
        # 计算重复工具调用和错误步骤
        tool_calls = [step.action.tool_name for step in trace.steps if step.action]
        failed_calls = [step for step in trace.steps if step.action and not step.action.success]
        
        # 重复调用惩罚
        unique_tools = len(set(tool_calls))
        total_calls = len(tool_calls)
        repetition_ratio = 1 - (unique_tools / total_calls) if total_calls > 0 else 0
        
        # 失败调用惩罚
        failure_ratio = len(failed_calls) / len(trace.steps) if trace.steps else 0
        
        return min(1.0, repetition_ratio * 0.5 + failure_ratio * 0.5)
    
    def _calculate_improvement_trend(self, trend_data: List[Dict]) -> str:
        """计算改进趋势"""
        if len(trend_data) < 2:
            return "insufficient_data"
        
        recent_avg = statistics.mean([d["average_quality"] for d in trend_data[-3:]])
        early_avg = statistics.mean([d["average_quality"] for d in trend_data[:3]])
        
        if recent_avg > early_avg * 1.1:
            return "improving"
        elif recent_avg < early_avg * 0.9:
            return "declining"
        else:
            return "stable"
    
    def _generate_quality_recommendations(self, metrics: List[ThoughtQualityMetrics]) -> List[str]:
        """生成质量改进建议"""
        recommendations = []
        
        if not metrics:
            return recommendations
        
        avg_coherence = statistics.mean([m.logical_coherence for m in metrics])
        avg_alignment = statistics.mean([m.goal_alignment for m in metrics])
        avg_density = statistics.mean([m.information_density for m in metrics])
        avg_clarity = statistics.mean([m.decision_clarity for m in metrics])
        
        if avg_coherence < 0.6:
            recommendations.append("增强逻辑连贯性：使用更多逻辑连接词和因果关系表达")
        
        if avg_alignment < 0.6:
            recommendations.append("提高目标对齐度：确保思考内容与任务目标紧密相关")
        
        if avg_density < 0.4:
            recommendations.append("增加信息密度：包含更多具体数据和技术细节")
        
        if avg_clarity < 0.5:
            recommendations.append("提升决策清晰度：使用更明确的行动导向语言")
        
        return recommendations
    
    def _analyze_task_types(self, traces: List[ExecutionTrace]) -> Dict[str, Any]:
        """分析任务类型分布"""
        task_types = defaultdict(int)
        
        for trace in traces:
            task_lower = trace.task.lower()
            
            if any(keyword in task_lower for keyword in ['计算', '数学', '面积', '周长']):
                task_types['计算类'] += 1
            elif any(keyword in task_lower for keyword in ['搜索', '查找', '信息']):
                task_types['搜索类'] += 1
            elif any(keyword in task_lower for keyword in ['文件', '创建', '读取']):
                task_types['文件操作类'] += 1
            else:
                task_types['其他类'] += 1
        
        return dict(task_types)
    
    def _analyze_failures(self, traces: List[ExecutionTrace]) -> Dict[str, Any]:
        """分析失败情况"""
        failed_traces = [t for t in traces if not t.success]
        
        if not failed_traces:
            return {"failure_rate": 0.0, "common_causes": []}
        
        failure_rate = len(failed_traces) / len(traces)
        
        # 分析常见失败原因
        common_causes = []
        for trace in failed_traces:
            if "达到最大步数限制" in trace.final_result:
                common_causes.append("步数限制")
            elif "执行异常" in trace.final_result:
                common_causes.append("执行异常")
            elif "工具调用失败" in trace.final_result:
                common_causes.append("工具故障")
            else:
                common_causes.append("其他原因")
        
        cause_counts = dict(Counter(common_causes))
        
        return {
            "failure_rate": round(failure_rate, 3),
            "total_failures": len(failed_traces),
            "common_causes": cause_counts
        }
    
    def _calculate_efficiency_distribution(self, ratios: List[float]) -> Dict[str, int]:
        """计算效率分布"""
        return {
            "高效": len([r for r in ratios if r > 0.8]),
            "良好": len([r for r in ratios if 0.6 < r <= 0.8]),
            "一般": len([r for r in ratios if 0.4 < r <= 0.6]),
            "较低": len([r for r in ratios if r <= 0.4])
        }
    
    def _identify_optimization_opportunities(self, metrics: List[TokenEfficiencyMetrics]) -> List[str]:
        """识别优化机会"""
        opportunities = []
        
        if not metrics:
            return opportunities
        
        avg_waste = statistics.mean([m.waste_ratio for m in metrics])
        avg_tokens_per_task = statistics.mean([m.tokens_per_task for m in metrics])
        
        if avg_waste > 0.3:
            opportunities.append("减少重复工具调用和错误步骤")
        
        if avg_tokens_per_task > 1000:
            opportunities.append("优化提示词长度，减少不必要的上下文")
        
        return opportunities
    
    def _generate_efficiency_recommendations(self, metrics: List[TokenEfficiencyMetrics]) -> List[str]:
        """生成效率改进建议"""
        recommendations = []
        
        if not metrics:
            return recommendations
        
        avg_efficiency = statistics.mean([m.efficiency_ratio for m in metrics])
        avg_optimization = statistics.mean([m.optimization_score for m in metrics])
        
        if avg_efficiency < 0.5:
            recommendations.append("提高Token使用效率：简化推理过程，直接执行关键操作")
        
        if avg_optimization < 0.6:
            recommendations.append("增强优化策略：减少冗余步骤，提高工具使用准确性")
        
        return recommendations
    
    def _calculate_cost_breakdown(self, metrics: List[TokenCostMetrics]) -> Dict[str, Any]:
        """计算成本分解"""
        if not metrics:
            return {}
        
        total_input_cost = sum((m.input_tokens / 1000) * self.token_prices['input'] for m in metrics)
        total_output_cost = sum((m.output_tokens / 1000) * self.token_prices['output'] for m in metrics)
        
        return {
            "input_cost": round(total_input_cost, 4),
            "output_cost": round(total_output_cost, 4),
            "input_percentage": round(total_input_cost / (total_input_cost + total_output_cost) * 100, 1) if (total_input_cost + total_output_cost) > 0 else 0,
            "output_percentage": round(total_output_cost / (total_input_cost + total_output_cost) * 100, 1) if (total_input_cost + total_output_cost) > 0 else 0
        }
    
    def _generate_cost_optimization_suggestions(self, metrics: List[TokenCostMetrics]) -> List[str]:
        """生成成本优化建议"""
        suggestions = []
        
        if not metrics:
            return suggestions
        
        avg_cost_per_task = statistics.mean([m.cost_per_task for m in metrics])
        
        if avg_cost_per_task > 0.01:  # 每任务成本超过1美分
            suggestions.append("考虑优化提示词设计以减少Token消耗")
        
        if avg_cost_per_task > 0.05:  # 每任务成本超过5美分
            suggestions.append("评估使用更经济的模型或调整任务复杂度")
        
        return suggestions
    
    def _generate_analysis_summary(self, thought_analysis: Dict, completion_analysis: Dict, 
                                 efficiency_analysis: Dict, cost_analysis: Dict) -> Dict[str, Any]:
        """生成分析摘要"""
        summary = {
            "overall_performance": "良好",
            "key_insights": [],
            "priority_actions": []
        }
        
        # 基于各维度分析生成关键洞察
        if thought_analysis.get("overall_statistics"):
            avg_quality = thought_analysis["overall_statistics"].get("average_overall", 0)
            if avg_quality > 0.8:
                summary["key_insights"].append("思维质量表现优秀")
            elif avg_quality < 0.5:
                summary["key_insights"].append("思维质量需要改进")
                summary["priority_actions"].append("优化推理逻辑和决策清晰度")
        
        if completion_analysis.get("overall_statistics"):
            success_rate = completion_analysis["overall_statistics"].get("success_rate", 0)
            if success_rate > 0.9:
                summary["key_insights"].append("任务完成率表现优秀")
            elif success_rate < 0.7:
                summary["key_insights"].append("任务完成率需要提升")
                summary["priority_actions"].append("分析失败原因并改进执行策略")
        
        if cost_analysis.get("overall_statistics"):
            total_cost = cost_analysis["overall_statistics"].get("total_cost", 0)
            if total_cost > 1.0:  # 总成本超过1美元
                summary["key_insights"].append("Token成本较高，需要优化")
                summary["priority_actions"].append("实施Token使用优化策略")
        
        return summary
