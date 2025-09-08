"""任务类型行为适配器"""
import re
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum


class TaskType(Enum):
    """任务类型枚举"""
    SEARCH = "search"           # 信息搜索型
    CALCULATION = "calculation" # 数学计算型
    COMPOSITE = "composite"     # 复合型（搜索+计算）
    KNOWLEDGE = "knowledge"     # 知识问答型
    FILE_OPS = "file_ops"      # 文件操作型
    ANALYSIS = "analysis"       # 分析推理型


@dataclass
class BehaviorPattern:
    """行为模式配置"""
    max_steps: int = 5
    reasoning_depth: str = "medium"  # minimal, medium, deep
    tool_strategy: str = "standard"  # aggressive, standard, conservative
    fallback_strategy: str = "knowledge_base"  # retry, knowledge_base, abort
    search_attempts_limit: int = 2
    quality_threshold: float = 0.7


class TaskBehaviorAdapter:
    """任务类型行为适配器"""
    
    def __init__(self):
        # 定义不同任务类型的行为模式
        self.behavior_patterns = {
            TaskType.SEARCH: BehaviorPattern(
                max_steps=4,
                reasoning_depth="medium",
                tool_strategy="aggressive",
                fallback_strategy="knowledge_base",
                search_attempts_limit=2,
                quality_threshold=0.6
            ),
            
            TaskType.CALCULATION: BehaviorPattern(
                max_steps=3,
                reasoning_depth="minimal",
                tool_strategy="direct",
                fallback_strategy="retry",
                search_attempts_limit=0,
                quality_threshold=0.8
            ),
            
            TaskType.COMPOSITE: BehaviorPattern(
                max_steps=6,
                reasoning_depth="deep",
                tool_strategy="coordinated",
                fallback_strategy="adaptive",
                search_attempts_limit=2,
                quality_threshold=0.7
            ),
            
            TaskType.KNOWLEDGE: BehaviorPattern(
                max_steps=3,
                reasoning_depth="deep",
                tool_strategy="minimal",
                fallback_strategy="knowledge_base",
                search_attempts_limit=0,
                quality_threshold=0.8
            ),
            
            TaskType.FILE_OPS: BehaviorPattern(
                max_steps=4,
                reasoning_depth="medium",
                tool_strategy="sequential",
                fallback_strategy="retry",
                search_attempts_limit=0,
                quality_threshold=0.7
            ),
            
            TaskType.ANALYSIS: BehaviorPattern(
                max_steps=7,
                reasoning_depth="deep",
                tool_strategy="comprehensive",
                fallback_strategy="synthesis",
                search_attempts_limit=3,
                quality_threshold=0.8
            )
        }
        
        # 任务分类关键词
        self.task_classification_keywords = {
            TaskType.SEARCH: ['搜索', '查找', '什么是', '介绍', '了解', '信息'],
            TaskType.CALCULATION: ['计算', '数学', '面积', '周长', '密度', '加', '减', '乘', '除'],
            TaskType.COMPOSITE: ['然后', '接着', '并且', '同时', '搜索.*计算', '计算.*搜索'],
            TaskType.KNOWLEDGE: ['解释', '说明', '原理', '为什么', '如何', '定义'],
            TaskType.FILE_OPS: ['文件', '创建', '写入', '读取', '保存', '目录'],
            TaskType.ANALYSIS: ['分析', '比较', '评估', '总结', '归纳', '综合']
        }
    
    def classify_task(self, task_description: str) -> TaskType:
        """分类任务类型"""
        task_lower = task_description.lower()
        
        # 计算每种类型的匹配分数
        type_scores = {}
        
        for task_type, keywords in self.task_classification_keywords.items():
            score = 0
            for keyword in keywords:
                if '.*' in keyword:  # 正则表达式关键词
                    if re.search(keyword, task_lower):
                        score += 2  # 正则匹配权重更高
                elif keyword in task_lower:
                    score += 1
            
            type_scores[task_type] = score
        
        # 特殊规则：复合任务检测
        if ('搜索' in task_lower and '计算' in task_lower) or ('然后' in task_lower and len(type_scores) > 1):
            return TaskType.COMPOSITE
        
        # 返回得分最高的任务类型
        if type_scores:
            best_type = max(type_scores.items(), key=lambda x: x[1])
            return best_type[0] if best_type[1] > 0 else TaskType.KNOWLEDGE
        
        return TaskType.KNOWLEDGE  # 默认类型
    
    def get_adapted_config(self, task_description: str) -> Dict[str, Any]:
        """获取适配的配置"""
        task_type = self.classify_task(task_description)
        pattern = self.behavior_patterns[task_type]
        
        return {
            "task_type": task_type.value,
            "max_steps": pattern.max_steps,
            "reasoning_depth": pattern.reasoning_depth,
            "tool_strategy": pattern.tool_strategy,
            "fallback_strategy": pattern.fallback_strategy,
            "search_attempts_limit": pattern.search_attempts_limit,
            "quality_threshold": pattern.quality_threshold,
            "specialized_prompts": self._get_specialized_prompts(task_type),
            "execution_hints": self._get_execution_hints(task_type)
        }
    
    def _get_specialized_prompts(self, task_type: TaskType) -> Dict[str, str]:
        """获取专门化的提示词"""
        prompts = {
            TaskType.SEARCH: {
                "prefix": "专注于信息获取和知识整合。",
                "strategy": "如果搜索2次未获得有效数据，立即使用知识库回答。",
                "completion": "提供准确、详细的信息总结。"
            },
            
            TaskType.CALCULATION: {
                "prefix": "专注于精确的数学计算。",
                "strategy": "直接使用计算工具，避免冗余推理。",
                "completion": "提供明确的计算结果和简要说明。"
            },
            
            TaskType.COMPOSITE: {
                "prefix": "需要协调多个工具完成复合任务。",
                "strategy": "按步骤执行：先获取信息，再进行计算或处理。",
                "completion": "整合多步结果，提供综合性答案。"
            },
            
            TaskType.KNOWLEDGE: {
                "prefix": "基于知识库提供深度解答。",
                "strategy": "主要依赖内置知识，最小化工具使用。",
                "completion": "提供全面、准确的知识性回答。"
            },
            
            TaskType.FILE_OPS: {
                "prefix": "执行文件系统操作任务。",
                "strategy": "按顺序执行文件操作，每步验证结果。",
                "completion": "确认操作成功并提供结果反馈。"
            },
            
            TaskType.ANALYSIS: {
                "prefix": "进行深度分析和推理。",
                "strategy": "多角度分析，使用多种工具收集信息。",
                "completion": "提供结构化的分析结论。"
            }
        }
        
        return prompts.get(task_type, prompts[TaskType.KNOWLEDGE])
    
    def _get_execution_hints(self, task_type: TaskType) -> List[str]:
        """获取执行提示"""
        hints = {
            TaskType.SEARCH: [
                "优先使用web_search工具获取最新信息",
                "如果搜索结果质量不佳，快速切换到知识库",
                "关注搜索结果中的具体数据和数字"
            ],
            
            TaskType.CALCULATION: [
                "直接调用calculator工具，避免过度思考",
                "验证计算结果的合理性",
                "提供清晰的计算步骤说明"
            ],
            
            TaskType.COMPOSITE: [
                "先完成信息收集，再进行数据处理",
                "确保每个子任务都有明确的输出",
                "最后整合所有结果"
            ],
            
            TaskType.KNOWLEDGE: [
                "主要依赖内置知识回答",
                "提供结构化和详细的解答",
                "避免不必要的工具调用"
            ],
            
            TaskType.FILE_OPS: [
                "按照创建→写入→读取的顺序执行",
                "每步操作后验证结果",
                "处理可能的文件权限问题"
            ],
            
            TaskType.ANALYSIS: [
                "从多个角度收集信息",
                "使用总结工具整理分析结果",
                "提供有见地的结论"
            ]
        }
        
        return hints.get(task_type, ["根据任务特点灵活执行"])
    
    def analyze_execution_pattern(self, trace) -> Dict[str, Any]:
        """分析执行模式"""
        if not trace.steps:
            return {"error": "无执行步骤"}
        
        # 分析工具使用模式
        tool_usage = [step.action.tool_name for step in trace.steps if step.action]
        tool_transitions = [(tool_usage[i], tool_usage[i+1]) for i in range(len(tool_usage)-1)]
        
        # 分析推理模式
        reasoning_lengths = [len(step.thought) for step in trace.steps]
        avg_reasoning_length = sum(reasoning_lengths) / len(reasoning_lengths)
        
        # 分析执行效率
        step_durations = [step.duration for step in trace.steps]
        total_duration = sum(step_durations)
        
        return {
            "identified_task_type": self.classify_task(trace.task).value,
            "execution_efficiency": {
                "total_steps": len(trace.steps),
                "total_duration": total_duration,
                "avg_step_duration": total_duration / len(trace.steps),
                "tool_usage_pattern": tool_usage,
                "tool_transitions": tool_transitions
            },
            "reasoning_analysis": {
                "avg_reasoning_length": avg_reasoning_length,
                "reasoning_depth": "deep" if avg_reasoning_length > 100 else "shallow",
                "consistency": self._analyze_reasoning_consistency(trace.steps)
            },
            "pattern_effectiveness": self._evaluate_pattern_effectiveness(trace),
            "optimization_suggestions": self._suggest_pattern_optimizations(trace)
        }
    
    def _analyze_reasoning_consistency(self, steps) -> float:
        """分析推理一致性"""
        if len(steps) < 2:
            return 1.0
        
        consistency_scores = []
        for i in range(1, len(steps)):
            prev_thought = steps[i-1].thought.lower()
            curr_thought = steps[i].thought.lower()
            
            # 计算主题连续性
            prev_words = set(prev_thought.split())
            curr_words = set(curr_thought.split())
            overlap = len(prev_words.intersection(curr_words))
            union = len(prev_words.union(curr_words))
            
            consistency = overlap / union if union > 0 else 0
            consistency_scores.append(consistency)
        
        return sum(consistency_scores) / len(consistency_scores)
    
    def _evaluate_pattern_effectiveness(self, trace) -> Dict[str, Any]:
        """评估模式有效性"""
        task_type = self.classify_task(trace.task)
        expected_pattern = self.behavior_patterns[task_type]
        
        # 评估是否符合预期模式
        actual_steps = len(trace.steps)
        expected_steps = expected_pattern.max_steps
        
        step_efficiency = 1.0 if actual_steps <= expected_steps else expected_steps / actual_steps
        
        # 评估工具使用是否合理
        used_tools = [step.action.tool_name for step in trace.steps if step.action]
        tool_effectiveness = self._evaluate_tool_usage_effectiveness(task_type, used_tools)
        
        return {
            "step_efficiency": step_efficiency,
            "tool_effectiveness": tool_effectiveness,
            "pattern_adherence": (step_efficiency + tool_effectiveness) / 2,
            "success_rate": 1.0 if trace.success else 0.0
        }
    
    def _evaluate_tool_usage_effectiveness(self, task_type: TaskType, used_tools: List[str]) -> float:
        """评估工具使用有效性"""
        expected_tools = {
            TaskType.SEARCH: ['web_search', 'search'],
            TaskType.CALCULATION: ['calculator'],
            TaskType.COMPOSITE: ['web_search', 'calculator', 'search'],
            TaskType.KNOWLEDGE: [],  # 主要不使用工具
            TaskType.FILE_OPS: ['file_operations'],
            TaskType.ANALYSIS: ['web_search', 'summarize', 'extract_data']
        }
        
        expected = set(expected_tools.get(task_type, []))
        actual = set(used_tools)
        
        if not expected:  # 知识型任务，工具使用越少越好
            return max(0.0, 1.0 - len(actual) * 0.2)
        
        # 计算工具使用匹配度
        relevant_tools = len(expected.intersection(actual))
        irrelevant_tools = len(actual - expected)
        
        effectiveness = (relevant_tools - irrelevant_tools * 0.5) / max(len(expected), 1)
        return max(0.0, min(1.0, effectiveness))
    
    def _suggest_pattern_optimizations(self, trace) -> List[str]:
        """建议模式优化"""
        suggestions = []
        task_type = self.classify_task(trace.task)
        
        # 基于任务类型的具体建议
        if task_type == TaskType.SEARCH:
            search_attempts = sum(1 for step in trace.steps 
                                if step.action and step.action.tool_name in ['web_search', 'search'])
            if search_attempts > 2:
                suggestions.append("搜索尝试过多，建议更快切换到知识库回答")
        
        elif task_type == TaskType.CALCULATION:
            reasoning_lengths = [len(step.thought) for step in trace.steps]
            avg_length = sum(reasoning_lengths) / len(reasoning_lengths) if reasoning_lengths else 0
            if avg_length > 80:
                suggestions.append("计算任务推理过于冗长，建议简化思考过程")
        
        elif task_type == TaskType.COMPOSITE:
            tool_usage = [step.action.tool_name for step in trace.steps if step.action]
            if len(set(tool_usage)) < 2:
                suggestions.append("复合任务应使用多种工具，当前工具使用单一")
        
        # 通用优化建议
        if len(trace.steps) > self.behavior_patterns[task_type].max_steps:
            suggestions.append(f"执行步数({len(trace.steps)})超出预期({self.behavior_patterns[task_type].max_steps})，建议优化执行策略")
        
        if not trace.success:
            suggestions.append("任务未成功完成，建议检查错误处理和回退机制")
        
        return suggestions if suggestions else ["执行模式良好，无需调整"]
    
    def get_dynamic_prompt_adjustments(self, task_type: TaskType, current_step: int, 
                                     quality_score: float) -> Dict[str, str]:
        """获取动态提示词调整"""
        pattern = self.behavior_patterns[task_type]
        specialized_prompts = self._get_specialized_prompts(task_type)
        
        adjustments = {
            "reasoning_guidance": self._get_reasoning_guidance(pattern.reasoning_depth, quality_score),
            "tool_strategy_hint": self._get_tool_strategy_hint(pattern.tool_strategy, current_step),
            "completion_guidance": specialized_prompts["completion"]
        }
        
        # 基于当前质量动态调整
        if quality_score < pattern.quality_threshold:
            adjustments["quality_boost"] = "增强推理深度和逻辑连贯性"
        elif quality_score > 0.9:
            adjustments["efficiency_boost"] = "质量优秀，可适当简化表达"
        
        return adjustments
    
    def _get_reasoning_guidance(self, depth: str, quality_score: float) -> str:
        """获取推理指导"""
        base_guidance = {
            "minimal": "简洁思考，直接行动",
            "medium": "适度分析，平衡思考与行动",
            "deep": "深度推理，全面分析各种可能性"
        }
        
        guidance = base_guidance.get(depth, base_guidance["medium"])
        
        # 基于质量调整
        if quality_score < 0.5:
            guidance += "。增强逻辑性和目标导向性"
        
        return guidance
    
    def _get_tool_strategy_hint(self, strategy: str, current_step: int) -> str:
        """获取工具策略提示"""
        strategies = {
            "aggressive": "积极使用工具，快速获取所需信息",
            "direct": "直接调用目标工具，避免中间步骤",
            "coordinated": "协调使用多个工具，确保信息流畅传递",
            "minimal": "最小化工具使用，主要依赖知识库",
            "sequential": "按顺序执行工具操作，每步验证结果",
            "comprehensive": "全面使用各种工具收集信息"
        }
        
        base_hint = strategies.get(strategy, strategies["direct"])
        
        # 基于当前步数调整
        if current_step > 3:
            base_hint += "。注意控制执行步数，避免冗余操作"
        
        return base_hint
    
    def get_performance_analysis(self, execution_history: List) -> Dict[str, Any]:
        """获取性能分析"""
        if not execution_history:
            return {"status": "no_data"}
        
        # 按任务类型分组分析
        type_performance = {}
        
        for trace in execution_history:
            task_type = self.classify_task(trace.task)
            if task_type not in type_performance:
                type_performance[task_type] = {
                    "executions": [],
                    "avg_steps": 0,
                    "avg_duration": 0,
                    "success_rate": 0
                }
            
            type_performance[task_type]["executions"].append({
                "steps": len(trace.steps),
                "duration": trace.total_duration,
                "success": trace.success
            })
        
        # 计算统计信息
        for task_type, data in type_performance.items():
            executions = data["executions"]
            data["avg_steps"] = sum(e["steps"] for e in executions) / len(executions)
            data["avg_duration"] = sum(e["duration"] for e in executions) / len(executions)
            data["success_rate"] = sum(1 for e in executions if e["success"]) / len(executions)
        
        return {
            "task_type_performance": {k.value: v for k, v in type_performance.items()},
            "overall_patterns": self._identify_overall_patterns(type_performance),
            "optimization_opportunities": self._identify_optimization_opportunities(type_performance)
        }
    
    def _identify_overall_patterns(self, type_performance: Dict) -> Dict[str, str]:
        """识别整体模式"""
        patterns = {}
        
        for task_type, data in type_performance.items():
            if data["success_rate"] > 0.8:
                patterns[task_type.value] = "高效执行"
            elif data["avg_steps"] > self.behavior_patterns[task_type].max_steps:
                patterns[task_type.value] = "步骤冗余"
            elif data["success_rate"] < 0.6:
                patterns[task_type.value] = "需要优化"
            else:
                patterns[task_type.value] = "正常执行"
        
        return patterns
    
    def _identify_optimization_opportunities(self, type_performance: Dict) -> List[str]:
        """识别优化机会"""
        opportunities = []
        
        for task_type, data in type_performance.items():
            if data["avg_steps"] > self.behavior_patterns[task_type].max_steps * 1.5:
                opportunities.append(f"{task_type.value}类型任务步骤过多，需要简化流程")
            
            if data["success_rate"] < 0.7:
                opportunities.append(f"{task_type.value}类型任务成功率偏低，需要改进策略")
            
            if data["avg_duration"] > 30:  # 超过30秒
                opportunities.append(f"{task_type.value}类型任务执行时间过长，需要提升效率")
        
        return opportunities if opportunities else ["当前各类型任务执行良好"]
