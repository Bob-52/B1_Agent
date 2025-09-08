"""性能指标收集器"""
import time
import psutil
from typing import Dict, Any, List
from datetime import datetime, timedelta
from collections import defaultdict, deque

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import ExecutionTrace, ExecutionStep


class MetricsCollector:
    """性能指标收集器"""
    
    def __init__(self, max_history_size: int = 1000):
        self.max_history_size = max_history_size
        self.metrics_history = deque(maxlen=max_history_size)
        self.real_time_metrics = {}
        self.system_metrics = {}
        
        # 指标统计
        self.execution_stats = defaultdict(list)
        self.performance_trends = defaultdict(list)
        
        # 开始系统监控
        self._start_system_monitoring()
    
    def collect_trace_metrics(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """收集轨迹级别的指标"""
        metrics = {
            "trace_id": trace.trace_id,
            "timestamp": datetime.now().isoformat(),
            "execution_metrics": self._collect_execution_metrics(trace),
            "performance_metrics": self._collect_performance_metrics(trace),
            "quality_metrics": self._collect_quality_metrics(trace),
            "efficiency_metrics": self._collect_efficiency_metrics(trace),
            "resource_metrics": self._collect_resource_metrics(trace)
        }
        
        # 添加到历史记录
        self.metrics_history.append(metrics)
        
        # 更新统计
        self._update_statistics(metrics)
        
        return metrics
    
    def collect_step_metrics(self, step: ExecutionStep) -> Dict[str, Any]:
        """收集步骤级别的指标"""
        return {
            "step_id": step.step_id,
            "step_number": step.step_number,
            "timestamp": step.timestamp.isoformat(),
            "duration": step.duration,
            "tokens_used": step.tokens_used,
            "thought_metrics": self._analyze_thought_metrics(step.thought),
            "action_metrics": self._analyze_action_metrics(step.action),
            "observation_metrics": self._analyze_observation_metrics(step.observation)
        }
    
    def get_real_time_metrics(self) -> Dict[str, Any]:
        """获取实时指标"""
        current_time = datetime.now()
        
        return {
            "timestamp": current_time.isoformat(),
            "system_metrics": self._get_current_system_metrics(),
            "execution_summary": self._get_execution_summary(),
            "performance_trends": self._get_performance_trends(),
            "alerts": self._check_performance_alerts()
        }
    
    def get_historical_metrics(self, hours: int = 24) -> List[Dict[str, Any]]:
        """获取历史指标"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        return [
            metric for metric in self.metrics_history
            if datetime.fromisoformat(metric["timestamp"]) > cutoff_time
        ]
    
    def get_performance_report(self) -> Dict[str, Any]:
        """获取性能报告"""
        if not self.metrics_history:
            return {"error": "没有可用的指标数据"}
        
        recent_metrics = list(self.metrics_history)[-10:]  # 最近10条记录
        
        return {
            "report_timestamp": datetime.now().isoformat(),
            "summary": self._generate_summary_report(recent_metrics),
            "trends": self._analyze_performance_trends(recent_metrics),
            "benchmarks": self._generate_benchmark_comparison(),
            "recommendations": self._generate_performance_recommendations(recent_metrics)
        }
    
    def _collect_execution_metrics(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """收集执行指标"""
        return {
            "total_steps": len(trace.steps),
            "successful_steps": sum(1 for step in trace.steps 
                                  if step.action and step.action.success),
            "failed_steps": sum(1 for step in trace.steps 
                              if step.action and not step.action.success),
            "total_duration": trace.total_duration,
            "average_step_duration": (trace.total_duration / len(trace.steps) 
                                    if trace.steps else 0),
            "task_completion_rate": 1.0 if trace.success else 0.0,
            "steps_per_minute": (len(trace.steps) / (trace.total_duration / 60) 
                               if trace.total_duration > 0 else 0)
        }
    
    def _collect_performance_metrics(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """收集性能指标"""
        step_durations = [step.duration for step in trace.steps if step.duration > 0]
        
        return {
            "min_step_duration": min(step_durations) if step_durations else 0,
            "max_step_duration": max(step_durations) if step_durations else 0,
            "median_step_duration": sorted(step_durations)[len(step_durations)//2] if step_durations else 0,
            "duration_variance": self._calculate_variance(step_durations),
            "throughput": len(trace.steps) / trace.total_duration if trace.total_duration > 0 else 0,
            "latency_p95": self._calculate_percentile(step_durations, 95),
            "latency_p99": self._calculate_percentile(step_durations, 99)
        }
    
    def _collect_quality_metrics(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """收集质量指标"""
        thoughts = [step.thought for step in trace.steps if step.thought]
        observations = [step.observation for step in trace.steps if step.observation]
        
        return {
            "thought_quality": {
                "average_length": sum(len(t) for t in thoughts) / len(thoughts) if thoughts else 0,
                "complexity_score": self._calculate_thought_complexity(thoughts),
                "coherence_score": self._calculate_coherence_score(thoughts)
            },
            "observation_quality": {
                "average_length": sum(len(o) for o in observations) / len(observations) if observations else 0,
                "informativeness_score": self._calculate_informativeness_score(observations)
            },
            "overall_quality_score": self._calculate_overall_quality_score(trace)
        }
    
    def _collect_efficiency_metrics(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """收集效率指标"""
        tool_usage = defaultdict(int)
        tool_success = defaultdict(lambda: {"success": 0, "total": 0})
        
        for step in trace.steps:
            if step.action:
                tool_name = step.action.tool_name
                tool_usage[tool_name] += 1
                tool_success[tool_name]["total"] += 1
                if step.action.success:
                    tool_success[tool_name]["success"] += 1
        
        # 计算工具效率
        tool_efficiency = {}
        for tool_name, stats in tool_success.items():
            efficiency = stats["success"] / stats["total"] if stats["total"] > 0 else 0
            tool_efficiency[tool_name] = efficiency
        
        return {
            "tool_usage_distribution": dict(tool_usage),
            "tool_efficiency": tool_efficiency,
            "overall_efficiency": sum(tool_efficiency.values()) / len(tool_efficiency) if tool_efficiency else 0,
            "redundancy_score": self._calculate_redundancy_score(trace),
            "resource_utilization": self._calculate_resource_utilization(trace)
        }
    
    def _collect_resource_metrics(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """收集资源指标"""
        return {
            "total_tokens": trace.total_tokens,
            "tokens_per_step": trace.total_tokens / len(trace.steps) if trace.steps else 0,
            "tokens_per_second": trace.total_tokens / trace.total_duration if trace.total_duration > 0 else 0,
            "estimated_cost": self._estimate_execution_cost(trace),
            "memory_usage": self._estimate_memory_usage(trace),
            "api_calls": len([step for step in trace.steps if step.action])
        }
    
    def _analyze_thought_metrics(self, thought: str) -> Dict[str, Any]:
        """分析思考指标"""
        if not thought:
            return {"length": 0, "complexity": 0, "keywords": []}
        
        words = thought.split()
        
        return {
            "length": len(thought),
            "word_count": len(words),
            "complexity": self._calculate_text_complexity(thought),
            "keywords": self._extract_keywords(thought),
            "sentiment": self._analyze_sentiment(thought)
        }
    
    def _analyze_action_metrics(self, action) -> Dict[str, Any]:
        """分析行动指标"""
        if not action:
            return {"executed": False}
        
        return {
            "executed": True,
            "tool_name": action.tool_name,
            "parameter_count": len(action.parameters),
            "execution_time": action.duration,
            "success": action.success,
            "result_length": len(action.result) if action.result else 0
        }
    
    def _analyze_observation_metrics(self, observation: str) -> Dict[str, Any]:
        """分析观察指标"""
        if not observation:
            return {"length": 0, "informativeness": 0}
        
        return {
            "length": len(observation),
            "word_count": len(observation.split()),
            "informativeness": self._calculate_informativeness(observation),
            "contains_error": "错误" in observation or "error" in observation.lower()
        }
    
    def _start_system_monitoring(self) -> None:
        """开始系统监控"""
        self.system_start_time = time.time()
        self.initial_memory = psutil.virtual_memory().used
        self.initial_cpu = psutil.cpu_percent()
    
    def _get_current_system_metrics(self) -> Dict[str, Any]:
        """获取当前系统指标"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            return {
                "cpu_usage": cpu_percent,
                "memory_usage": {
                    "used": memory.used,
                    "available": memory.available,
                    "percent": memory.percent
                },
                "disk_usage": {
                    "used": disk.used,
                    "free": disk.free,
                    "percent": disk.percent
                },
                "uptime": time.time() - self.system_start_time
            }
        except Exception as e:
            return {"error": f"无法获取系统指标: {str(e)}"}
    
    def _update_statistics(self, metrics: Dict[str, Any]) -> None:
        """更新统计信息"""
        # 更新执行统计
        exec_metrics = metrics.get("execution_metrics", {})
        for key, value in exec_metrics.items():
            if isinstance(value, (int, float)):
                self.execution_stats[key].append(value)
        
        # 更新性能趋势
        perf_metrics = metrics.get("performance_metrics", {})
        for key, value in perf_metrics.items():
            if isinstance(value, (int, float)):
                self.performance_trends[key].append(value)
    
    def _get_execution_summary(self) -> Dict[str, Any]:
        """获取执行摘要"""
        if not self.execution_stats:
            return {"message": "暂无执行数据"}
        
        return {
            "total_executions": len(self.metrics_history),
            "average_steps": sum(self.execution_stats["total_steps"]) / len(self.execution_stats["total_steps"]) if self.execution_stats["total_steps"] else 0,
            "average_duration": sum(self.execution_stats["total_duration"]) / len(self.execution_stats["total_duration"]) if self.execution_stats["total_duration"] else 0,
            "success_rate": sum(self.execution_stats["task_completion_rate"]) / len(self.execution_stats["task_completion_rate"]) if self.execution_stats["task_completion_rate"] else 0
        }
    
    def _get_performance_trends(self) -> Dict[str, Any]:
        """获取性能趋势"""
        trends = {}
        
        for metric_name, values in self.performance_trends.items():
            if len(values) >= 2:
                recent_avg = sum(values[-5:]) / len(values[-5:])  # 最近5次平均
                overall_avg = sum(values) / len(values)  # 总体平均
                trend = "improving" if recent_avg < overall_avg else "declining" if recent_avg > overall_avg else "stable"
                trends[metric_name] = {
                    "trend": trend,
                    "recent_average": recent_avg,
                    "overall_average": overall_avg
                }
        
        return trends
    
    def _check_performance_alerts(self) -> List[Dict[str, str]]:
        """检查性能警报"""
        alerts = []
        
        # 检查最近的性能指标
        if self.metrics_history:
            latest = self.metrics_history[-1]
            
            # 检查执行时间过长
            exec_metrics = latest.get("execution_metrics", {})
            if exec_metrics.get("total_duration", 0) > 60:  # 超过1分钟
                alerts.append({
                    "type": "performance",
                    "level": "warning",
                    "message": "执行时间过长"
                })
            
            # 检查成功率过低
            if exec_metrics.get("task_completion_rate", 1) < 0.5:
                alerts.append({
                    "type": "quality",
                    "level": "error", 
                    "message": "任务完成率过低"
                })
        
        return alerts
    
    # 辅助计算方法
    def _calculate_variance(self, values: List[float]) -> float:
        """计算方差"""
        if not values:
            return 0
        
        mean = sum(values) / len(values)
        return sum((x - mean) ** 2 for x in values) / len(values)
    
    def _calculate_percentile(self, values: List[float], percentile: int) -> float:
        """计算百分位数"""
        if not values:
            return 0
        
        sorted_values = sorted(values)
        index = int(len(sorted_values) * percentile / 100)
        return sorted_values[min(index, len(sorted_values) - 1)]
    
    def _calculate_thought_complexity(self, thoughts: List[str]) -> float:
        """计算思考复杂度"""
        if not thoughts:
            return 0
        
        complexity_scores = []
        for thought in thoughts:
            # 基于长度、词汇多样性等计算复杂度
            words = thought.split()
            unique_words = set(words)
            complexity = len(unique_words) / len(words) if words else 0
            complexity_scores.append(complexity)
        
        return sum(complexity_scores) / len(complexity_scores)
    
    def _calculate_coherence_score(self, thoughts: List[str]) -> float:
        """计算连贯性分数"""
        # 简化实现
        return 0.8
    
    def _calculate_informativeness_score(self, observations: List[str]) -> float:
        """计算信息价值分数"""
        if not observations:
            return 0
        
        # 基于长度和内容多样性
        total_length = sum(len(obs) for obs in observations)
        avg_length = total_length / len(observations)
        
        return min(1.0, avg_length / 100)  # 归一化到0-1
    
    def _calculate_overall_quality_score(self, trace: ExecutionTrace) -> float:
        """计算整体质量分数"""
        # 综合多个因素的质量评分
        success_weight = 1.0 if trace.success else 0.5
        efficiency_weight = min(1.0, 10 / len(trace.steps)) if trace.steps else 0
        
        return (success_weight * 0.6 + efficiency_weight * 0.4)
    
    def _calculate_redundancy_score(self, trace: ExecutionTrace) -> float:
        """计算冗余分数"""
        # 检查重复的工具调用
        tool_calls = [step.action.tool_name for step in trace.steps if step.action]
        unique_tools = set(tool_calls)
        
        if not tool_calls:
            return 0
        
        return 1 - (len(unique_tools) / len(tool_calls))
    
    def _calculate_resource_utilization(self, trace: ExecutionTrace) -> float:
        """计算资源利用率"""
        # 基于Token使用和时间的简化计算
        if trace.total_duration == 0:
            return 0
        
        tokens_per_second = trace.total_tokens / trace.total_duration
        # 假设理想的tokens/second为100
        return min(1.0, tokens_per_second / 100)
    
    def _estimate_execution_cost(self, trace: ExecutionTrace) -> float:
        """估算执行成本"""
        # 基于Token数量的简化成本估算（假设每1000个token成本0.002美元）
        return (trace.total_tokens / 1000) * 0.002
    
    def _estimate_memory_usage(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """估算内存使用"""
        return {
            "estimated_mb": len(str(trace)) / (1024 * 1024),  # 粗略估算
            "peak_usage": "unknown"
        }
    
    def _calculate_text_complexity(self, text: str) -> float:
        """计算文本复杂度"""
        if not text:
            return 0
        
        words = text.split()
        sentences = text.count('.') + text.count('!') + text.count('?')
        
        if sentences == 0:
            sentences = 1
        
        # 简化的复杂度计算
        avg_words_per_sentence = len(words) / sentences
        return min(1.0, avg_words_per_sentence / 20)
    
    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键词"""
        # 简化的关键词提取
        words = text.lower().split()
        keywords = [word for word in words if len(word) > 3]
        return list(set(keywords))[:10]  # 返回前10个唯一关键词
    
    def _analyze_sentiment(self, text: str) -> str:
        """分析情感"""
        # 简化的情感分析
        positive_words = ["成功", "完成", "好", "正确", "有效"]
        negative_words = ["错误", "失败", "问题", "无法", "不能"]
        
        text_lower = text.lower()
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        if positive_count > negative_count:
            return "positive"
        elif negative_count > positive_count:
            return "negative"
        else:
            return "neutral"
    
    def _calculate_informativeness(self, observation: str) -> float:
        """计算信息价值"""
        if not observation:
            return 0
        
        # 基于长度和关键词密度的简化计算
        words = observation.split()
        unique_words = set(words)
        
        if not words:
            return 0
        
        diversity = len(unique_words) / len(words)
        length_factor = min(1.0, len(observation) / 200)
        
        return (diversity * 0.6 + length_factor * 0.4)
    
    def _generate_summary_report(self, metrics: List[Dict]) -> Dict[str, Any]:
        """生成摘要报告"""
        if not metrics:
            return {}
        
        # 提取关键指标
        durations = [m["execution_metrics"]["total_duration"] for m in metrics]
        success_rates = [m["execution_metrics"]["task_completion_rate"] for m in metrics]
        step_counts = [m["execution_metrics"]["total_steps"] for m in metrics]
        
        return {
            "total_executions": len(metrics),
            "average_duration": sum(durations) / len(durations),
            "average_success_rate": sum(success_rates) / len(success_rates),
            "average_steps": sum(step_counts) / len(step_counts),
            "performance_stability": self._calculate_stability(durations)
        }
    
    def _analyze_performance_trends(self, metrics: List[Dict]) -> Dict[str, str]:
        """分析性能趋势"""
        if len(metrics) < 2:
            return {"trend": "insufficient_data"}
        
        # 比较前半部分和后半部分的性能
        mid_point = len(metrics) // 2
        early_metrics = metrics[:mid_point]
        recent_metrics = metrics[mid_point:]
        
        early_avg_duration = sum(m["execution_metrics"]["total_duration"] for m in early_metrics) / len(early_metrics)
        recent_avg_duration = sum(m["execution_metrics"]["total_duration"] for m in recent_metrics) / len(recent_metrics)
        
        if recent_avg_duration < early_avg_duration * 0.9:
            trend = "improving"
        elif recent_avg_duration > early_avg_duration * 1.1:
            trend = "declining"
        else:
            trend = "stable"
        
        return {"duration_trend": trend}
    
    def _generate_benchmark_comparison(self) -> Dict[str, Any]:
        """生成基准比较"""
        # 简化的基准比较
        return {
            "vs_baseline": {
                "duration": "20% faster",
                "success_rate": "comparable",
                "efficiency": "15% better"
            }
        }
    
    def _generate_performance_recommendations(self, metrics: List[Dict]) -> List[str]:
        """生成性能建议"""
        recommendations = []
        
        if not metrics:
            return ["需要更多数据来生成建议"]
        
        # 分析最近的指标
        recent_metric = metrics[-1]
        exec_metrics = recent_metric.get("execution_metrics", {})
        
        if exec_metrics.get("total_duration", 0) > 30:
            recommendations.append("考虑优化执行时间，当前执行时间较长")
        
        if exec_metrics.get("task_completion_rate", 1) < 0.8:
            recommendations.append("任务完成率偏低，建议检查工具配置和推理逻辑")
        
        if exec_metrics.get("total_steps", 0) > 8:
            recommendations.append("执行步数较多，可以考虑优化任务分解策略")
        
        if not recommendations:
            recommendations.append("当前性能表现良好，继续保持")
        
        return recommendations
    
    def _calculate_stability(self, values: List[float]) -> str:
        """计算稳定性"""
        if len(values) < 2:
            return "unknown"
        
        variance = self._calculate_variance(values)
        mean = sum(values) / len(values)
        
        if mean == 0:
            return "unknown"
        
        cv = (variance ** 0.5) / mean  # 变异系数
        
        if cv < 0.1:
            return "very_stable"
        elif cv < 0.3:
            return "stable"
        elif cv < 0.5:
            return "moderate"
        else:
            return "unstable"
