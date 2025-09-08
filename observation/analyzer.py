"""决策分析器"""
import re
from typing import Dict, Any, List, Optional
from collections import Counter

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import ExecutionTrace, ExecutionStep


class DecisionAnalyzer:
    """决策分析器"""
    
    def __init__(self):
        self.analysis_cache = {}
    
    def analyze_trace(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """分析完整执行轨迹"""
        if trace.trace_id in self.analysis_cache:
            return self.analysis_cache[trace.trace_id]
        
        analysis = {
            "trace_id": trace.trace_id,
            "task": trace.task,
            "overall_performance": self._analyze_overall_performance(trace),
            "reasoning_quality": self._analyze_reasoning_quality(trace),
            "tool_selection": self._analyze_tool_selection(trace),
            "execution_patterns": self._analyze_execution_patterns(trace),
            "error_analysis": self._analyze_errors(trace),
            "efficiency_metrics": self._analyze_efficiency(trace)
        }
        
        self.analysis_cache[trace.trace_id] = analysis
        return analysis
    
    def analyze_step(self, step: ExecutionStep, context: List[ExecutionStep] = None) -> Dict[str, Any]:
        """分析单个执行步骤"""
        return {
            "step_id": step.step_id,
            "step_number": step.step_number,
            "thought_analysis": self._analyze_thought_quality(step.thought),
            "action_analysis": self._analyze_action_choice(step, context or []),
            "observation_analysis": self._analyze_observation(step.observation),
            "performance_metrics": {
                "duration": step.duration,
                "tokens_used": step.tokens_used,
                "thought_length": len(step.thought),
                "observation_length": len(step.observation)
            }
        }
    
    def _analyze_overall_performance(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """分析整体性能"""
        total_steps = len(trace.steps)
        successful_actions = sum(1 for step in trace.steps 
                               if step.action and step.action.success)
        total_actions = sum(1 for step in trace.steps if step.action)
        
        return {
            "task_completed": trace.success,
            "total_steps": total_steps,
            "action_success_rate": successful_actions / total_actions if total_actions > 0 else 0,
            "average_step_duration": trace.total_duration / total_steps if total_steps > 0 else 0,
            "efficiency_score": self._calculate_efficiency_score(trace),
            "completion_quality": self._assess_completion_quality(trace)
        }
    
    def _analyze_reasoning_quality(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """分析推理质量"""
        thoughts = [step.thought for step in trace.steps if step.thought]
        
        if not thoughts:
            return {"error": "没有找到推理内容"}
        
        # 分析推理模式
        reasoning_patterns = self._identify_reasoning_patterns(thoughts)
        
        # 分析推理连贯性
        coherence_score = self._calculate_coherence_score(thoughts)
        
        # 分析推理深度
        depth_analysis = self._analyze_reasoning_depth(thoughts)
        
        return {
            "total_thoughts": len(thoughts),
            "average_thought_length": sum(len(t) for t in thoughts) / len(thoughts),
            "reasoning_patterns": reasoning_patterns,
            "coherence_score": coherence_score,
            "depth_analysis": depth_analysis,
            "complexity_indicators": self._identify_complexity_indicators(thoughts)
        }
    
    def _analyze_tool_selection(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """分析工具选择策略"""
        tool_usage = []
        tool_transitions = []
        
        prev_tool = None
        for step in trace.steps:
            if step.action:
                tool_name = step.action.tool_name
                tool_usage.append(tool_name)
                
                if prev_tool and prev_tool != tool_name:
                    tool_transitions.append((prev_tool, tool_name))
                
                prev_tool = tool_name
        
        tool_counts = Counter(tool_usage)
        transition_patterns = Counter(tool_transitions)
        
        return {
            "tool_usage_distribution": dict(tool_counts),
            "tool_transition_patterns": dict(transition_patterns),
            "tool_diversity": len(set(tool_usage)),
            "most_used_tool": tool_counts.most_common(1)[0] if tool_counts else None,
            "tool_selection_rationale": self._analyze_tool_selection_rationale(trace),
            "tool_effectiveness": self._analyze_tool_effectiveness(trace)
        }
    
    def _analyze_execution_patterns(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """分析执行模式"""
        patterns = {
            "step_durations": [step.duration for step in trace.steps],
            "thought_lengths": [len(step.thought) for step in trace.steps],
            "action_frequency": sum(1 for step in trace.steps if step.action) / len(trace.steps) if trace.steps else 0,
            "error_distribution": self._analyze_error_distribution(trace),
            "temporal_patterns": self._analyze_temporal_patterns(trace)
        }
        
        return patterns
    
    def _analyze_errors(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """分析错误情况"""
        errors = []
        error_recovery = []
        
        for i, step in enumerate(trace.steps):
            if step.action and not step.action.success:
                error_info = {
                    "step_number": step.step_number,
                    "tool_name": step.action.tool_name,
                    "error_message": step.action.error_message,
                    "context": step.thought[:100] + "..." if len(step.thought) > 100 else step.thought
                }
                errors.append(error_info)
                
                # 分析错误恢复
                if i + 1 < len(trace.steps):
                    next_step = trace.steps[i + 1]
                    recovery_info = {
                        "error_step": step.step_number,
                        "recovery_step": next_step.step_number,
                        "recovery_strategy": self._identify_recovery_strategy(step, next_step)
                    }
                    error_recovery.append(recovery_info)
        
        return {
            "total_errors": len(errors),
            "error_rate": len(errors) / len(trace.steps) if trace.steps else 0,
            "error_details": errors,
            "recovery_analysis": error_recovery,
            "error_patterns": self._identify_error_patterns(errors)
        }
    
    def _analyze_efficiency(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """分析执行效率"""
        if not trace.steps:
            return {"error": "没有执行步骤"}
        
        # 时间效率
        time_metrics = {
            "total_duration": trace.total_duration,
            "average_step_time": trace.total_duration / len(trace.steps),
            "fastest_step": min(step.duration for step in trace.steps),
            "slowest_step": max(step.duration for step in trace.steps)
        }
        
        # Token效率
        token_metrics = {
            "total_tokens": trace.total_tokens,
            "average_tokens_per_step": trace.total_tokens / len(trace.steps) if trace.steps else 0,
            "tokens_per_second": trace.total_tokens / trace.total_duration if trace.total_duration > 0 else 0
        }
        
        # 任务效率
        task_metrics = {
            "steps_to_completion": len(trace.steps),
            "success_rate": 1.0 if trace.success else 0.0,
            "redundancy_score": self._calculate_redundancy_score(trace)
        }
        
        return {
            "time_efficiency": time_metrics,
            "token_efficiency": token_metrics,
            "task_efficiency": task_metrics,
            "overall_efficiency_score": self._calculate_overall_efficiency_score(trace)
        }
    
    def _analyze_thought_quality(self, thought: str) -> Dict[str, Any]:
        """分析思考质量"""
        if not thought:
            return {"quality_score": 0, "issues": ["思考内容为空"]}
        
        quality_indicators = {
            "length": len(thought),
            "has_plan": bool(re.search(r'(计划|plan|步骤|strategy)', thought, re.IGNORECASE)),
            "has_reasoning": bool(re.search(r'(因为|所以|由于|because|since|therefore)', thought, re.IGNORECASE)),
            "has_questions": bool(re.search(r'\?|？', thought)),
            "mentions_tools": bool(re.search(r'(工具|tool|使用|调用)', thought, re.IGNORECASE)),
            "shows_uncertainty": bool(re.search(r'(可能|也许|或许|might|maybe|perhaps)', thought, re.IGNORECASE))
        }
        
        # 计算质量分数
        quality_score = sum([
            min(quality_indicators["length"] / 50, 1.0) * 0.2,  # 长度合理性
            quality_indicators["has_plan"] * 0.25,  # 有计划
            quality_indicators["has_reasoning"] * 0.25,  # 有推理
            quality_indicators["mentions_tools"] * 0.2,  # 提到工具
            (1 - quality_indicators["shows_uncertainty"]) * 0.1  # 确定性
        ])
        
        return {
            "quality_score": quality_score,
            "indicators": quality_indicators,
            "word_count": len(thought.split()),
            "complexity": self._assess_thought_complexity(thought)
        }
    
    def _analyze_action_choice(self, step: ExecutionStep, context: List[ExecutionStep]) -> Dict[str, Any]:
        """分析行动选择"""
        if not step.action:
            return {"analysis": "没有执行行动"}
        
        action_analysis = {
            "tool_name": step.action.tool_name,
            "parameters_count": len(step.action.parameters),
            "execution_success": step.action.success,
            "execution_time": step.action.duration,
            "appropriateness_score": self._assess_action_appropriateness(step, context),
            "parameter_quality": self._assess_parameter_quality(step.action.parameters)
        }
        
        return action_analysis
    
    def _analyze_observation(self, observation: str) -> Dict[str, Any]:
        """分析观察结果"""
        if not observation:
            return {"quality": "empty"}
        
        return {
            "length": len(observation),
            "informativeness": self._assess_informativeness(observation),
            "contains_error": "错误" in observation or "error" in observation.lower(),
            "contains_success": "成功" in observation or "success" in observation.lower(),
            "actionable_info": self._extract_actionable_info(observation)
        }
    
    # 辅助方法
    def _calculate_efficiency_score(self, trace: ExecutionTrace) -> float:
        """计算效率分数"""
        if not trace.steps:
            return 0.0
        
        # 基于步数、时间和成功率的综合评分
        step_efficiency = max(0, 1 - (len(trace.steps) - 1) / 10)  # 步数越少越好
        time_efficiency = max(0, 1 - trace.total_duration / 60)  # 时间越短越好
        success_weight = 1.0 if trace.success else 0.5
        
        return (step_efficiency * 0.4 + time_efficiency * 0.4 + success_weight * 0.2)
    
    def _assess_completion_quality(self, trace: ExecutionTrace) -> str:
        """评估完成质量"""
        if not trace.success:
            return "未完成"
        
        if len(trace.steps) <= 3:
            return "高效完成"
        elif len(trace.steps) <= 7:
            return "正常完成"
        else:
            return "冗长完成"
    
    def _identify_reasoning_patterns(self, thoughts: List[str]) -> Dict[str, int]:
        """识别推理模式"""
        patterns = {
            "sequential": 0,  # 顺序推理
            "analytical": 0,  # 分析推理
            "creative": 0,   # 创造性推理
            "problem_solving": 0  # 问题解决
        }
        
        for thought in thoughts:
            thought_lower = thought.lower()
            if any(word in thought_lower for word in ["首先", "然后", "接下来", "最后"]):
                patterns["sequential"] += 1
            if any(word in thought_lower for word in ["分析", "考虑", "评估", "比较"]):
                patterns["analytical"] += 1
            if any(word in thought_lower for word in ["创新", "尝试", "实验", "新的"]):
                patterns["creative"] += 1
            if any(word in thought_lower for word in ["解决", "处理", "应对", "解决方案"]):
                patterns["problem_solving"] += 1
        
        return patterns
    
    def _calculate_coherence_score(self, thoughts: List[str]) -> float:
        """计算推理连贯性分数"""
        if len(thoughts) < 2:
            return 1.0
        
        # 简单的连贯性评估（基于关键词重叠）
        coherence_scores = []
        
        for i in range(1, len(thoughts)):
            prev_words = set(thoughts[i-1].lower().split())
            curr_words = set(thoughts[i].lower().split())
            
            # 计算词汇重叠度
            overlap = len(prev_words.intersection(curr_words))
            union = len(prev_words.union(curr_words))
            
            if union > 0:
                coherence_scores.append(overlap / union)
            else:
                coherence_scores.append(0)
        
        return sum(coherence_scores) / len(coherence_scores) if coherence_scores else 0
    
    def _analyze_reasoning_depth(self, thoughts: List[str]) -> Dict[str, Any]:
        """分析推理深度"""
        depth_indicators = {
            "average_length": sum(len(t) for t in thoughts) / len(thoughts),
            "uses_because": sum(1 for t in thoughts if "因为" in t or "because" in t.lower()),
            "uses_therefore": sum(1 for t in thoughts if "所以" in t or "therefore" in t.lower()),
            "asks_questions": sum(1 for t in thoughts if "?" in t or "？" in t),
            "considers_alternatives": sum(1 for t in thoughts if "或者" in t or "alternatively" in t.lower())
        }
        
        # 计算深度分数
        depth_score = min(1.0, (
            depth_indicators["uses_because"] * 0.3 +
            depth_indicators["uses_therefore"] * 0.3 +
            depth_indicators["asks_questions"] * 0.2 +
            depth_indicators["considers_alternatives"] * 0.2
        ) / len(thoughts))
        
        return {
            "depth_score": depth_score,
            "indicators": depth_indicators
        }
    
    def _identify_complexity_indicators(self, thoughts: List[str]) -> Dict[str, int]:
        """识别复杂性指标"""
        indicators = {
            "conditional_statements": 0,  # 条件语句
            "multi_step_plans": 0,       # 多步计划
            "uncertainty_expressions": 0, # 不确定性表达
            "meta_reasoning": 0          # 元推理
        }
        
        for thought in thoughts:
            thought_lower = thought.lower()
            
            if any(word in thought_lower for word in ["如果", "假如", "if", "when"]):
                indicators["conditional_statements"] += 1
            
            if any(word in thought_lower for word in ["步骤", "阶段", "step", "phase"]):
                indicators["multi_step_plans"] += 1
            
            if any(word in thought_lower for word in ["可能", "也许", "或许", "might", "maybe"]):
                indicators["uncertainty_expressions"] += 1
            
            if any(word in thought_lower for word in ["思考", "推理", "策略", "approach"]):
                indicators["meta_reasoning"] += 1
        
        return indicators
    
    # 其他辅助方法的简化实现
    def _analyze_tool_selection_rationale(self, trace: ExecutionTrace) -> str:
        """分析工具选择理由"""
        return "基于任务需求的合理选择"
    
    def _analyze_tool_effectiveness(self, trace: ExecutionTrace) -> Dict[str, float]:
        """分析工具有效性"""
        return {"overall_effectiveness": 0.8}
    
    def _analyze_error_distribution(self, trace: ExecutionTrace) -> Dict[str, int]:
        """分析错误分布"""
        return {"tool_errors": 0, "parameter_errors": 0}
    
    def _analyze_temporal_patterns(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """分析时间模式"""
        return {"pattern": "consistent"}
    
    def _identify_recovery_strategy(self, error_step: ExecutionStep, recovery_step: ExecutionStep) -> str:
        """识别恢复策略"""
        return "重试策略"
    
    def _identify_error_patterns(self, errors: List[Dict]) -> List[str]:
        """识别错误模式"""
        return ["参数错误", "工具调用失败"]
    
    def _calculate_redundancy_score(self, trace: ExecutionTrace) -> float:
        """计算冗余分数"""
        return 0.2
    
    def _calculate_overall_efficiency_score(self, trace: ExecutionTrace) -> float:
        """计算总体效率分数"""
        return 0.75
    
    def _assess_thought_complexity(self, thought: str) -> str:
        """评估思考复杂性"""
        if len(thought) < 50:
            return "简单"
        elif len(thought) < 150:
            return "中等"
        else:
            return "复杂"
    
    def _assess_action_appropriateness(self, step: ExecutionStep, context: List[ExecutionStep]) -> float:
        """评估行动适当性"""
        return 0.8
    
    def _assess_parameter_quality(self, parameters: Dict[str, Any]) -> str:
        """评估参数质量"""
        return "良好"
    
    def _assess_informativeness(self, observation: str) -> str:
        """评估信息价值"""
        if len(observation) < 20:
            return "低"
        elif len(observation) < 100:
            return "中等"
        else:
            return "高"
    
    def _extract_actionable_info(self, observation: str) -> List[str]:
        """提取可操作信息"""
        return ["信息已提取"]
