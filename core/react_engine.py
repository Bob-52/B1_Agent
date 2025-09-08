"""ReAct模式执行引擎"""
import json
import re
import time
from typing import Dict, Any, Optional, List
from datetime import datetime

from .models import ExecutionStep, ToolCall
from .tool_manager import ToolManager
from .memory import Memory


class ReActEngine:
    """ReAct模式执行引擎"""
    
    def __init__(self, llm_client, tool_manager: ToolManager, memory: Memory):
        self.llm_client = llm_client
        self.tool_manager = tool_manager
        self.memory = memory
        self.search_attempts = 0  # 搜索尝试计数器
        
        # 优化器组件（可选），由Agent在执行时动态传入
        self.optimization_config: Optional[Dict[str, Any]] = None
        
        # ReAct提示模板
        self.react_prompt_template = """你是一个智能助手，使用ReAct模式来解决问题。

ReAct模式包含三个步骤：
1. Thought（思考）: 分析当前情况，制定计划
2. Action（行动）: 选择并执行工具
3. Observation（观察）: 分析工具执行结果

可用工具：
{available_tools}

当前任务：{task}

执行历史：
{execution_history}

重要说明：
- 请只返回下一步的思考和行动，不要预测观察结果
- 仔细阅读观察结果中的完整信息，特别注意数字、年份、具体数据
- **搜索回退机制**：
  1) 第一次搜索：使用web_search工具获取信息
  2) 如果第一次搜索结果不含具体数据，可再试一次不同关键词
  3) **如果连续两次搜索都无法获得有效数据，立即停止搜索**
  4) **直接使用你的知识库回答问题，不要继续重复搜索**
- 关键：如果观察结果中已经包含具体的数字或年份，请立即使用这些数据
- 避免重复搜索相同或相似的关键词超过2次
- 如果搜索结果只显示通用描述而无具体数据，立即切换到知识库回答
- **重要：当任务完成时，请提供自然、易读的最终答案，避免使用工具格式化输出**
- **数据充分性检查**：如果搜索结果已经包含了问题所需的全部信息，立即停止搜索并提供答案
- **避免重复推理**：如果已经获得完整答案，不要重复相同的思考过程
- 最大化利用每次搜索获得的信息，不要忽视已有的数据
- **即使你认为某个操作可能无效，也应该尝试使用工具执行它，以便观察实际结果。**
- **如果任务描述不清晰，无法执行，请直接在 "Final Answer" 中向用户提问以获取更多信息。**

请按照以下格式回复：
Thought: [你的思考过程]
Action: [工具名称]
Action Input: {{"参数名": "参数值"}}

如果任务已完成，请回复：
Thought: [总结思考，包括对获得信息的分析]
Final Answer: [自然、易读的最终答案，用正常的对话语言回答用户问题]

示例1：如果搜索结果显示"Python由Guido van Rossum于1989年底发明"，你应该立即识别年份1989，然后使用计算器计算2024-1989=35年，最后回答"Python于1989年发明，到2024年已经发展了35年。"

示例2：对于人口密度计算，最终答案应该是"根据最新数据，北京市2023年常住人口为2184万人，面积16410平方公里，计算得出人口密度约为1331人/平方公里。"而不是工具格式化的输出。
"""
    
    def set_optimization_config(self, config: Dict[str, Any], quality_assessor, token_balancer):
        """设置优化配置"""
        self.optimization_config = config
        self.quality_assessor = quality_assessor
        self.token_balancer = token_balancer
        
        if config:
            # 根据任务类型调整搜索限制
            self.search_attempts_limit = config.get("search_attempts_limit", 2)
            print(f"优化配置已应用: {config['task_type']} 模式")
    
    def execute_step(self, task: str, step_number: int, optimization_config: Optional[Dict[str, Any]] = None) -> ExecutionStep:
        """执行单个ReAct步骤"""
        self.optimization_config = optimization_config
        start_time = time.time()
        
        step = ExecutionStep(
            step_number=step_number,
            timestamp=datetime.now()
        )
        
        try:
            # 1. 生成思考和行动
            response = self._generate_response(task)
            
            # 2. 解析响应
            parsed_response = self._parse_response(response)
            
            step.thought = parsed_response.get("thought", "")
            
            # 3. 检查是否完成任务
            if "final_answer" in parsed_response:
                step.observation = parsed_response['final_answer']
                return step
            
            # 4. 执行工具
            if "action" in parsed_response and "action_input" in parsed_response:
                action_name = parsed_response["action"]
                
                # 检查搜索回退机制（使用动态限制）
                search_limit = self.optimization_config.get("search_attempts_limit", 2) if self.optimization_config else 2
                if action_name in ["web_search", "search"] and self.search_attempts >= search_limit:
                    # 如果已经搜索N次且仍要搜索，强制使用知识库回答
                    fallback_answer = self._generate_knowledge_based_answer(step.thought, task)
                    step.observation = f"搜索功能暂时受限（已达{search_limit}次上限），基于知识库回答：{fallback_answer}"
                    return step
                
                tool_call = self.tool_manager.execute_tool(
                    action_name,
                    parsed_response["action_input"]
                )
                step.action = tool_call
                
                # 更新搜索计数器
                if action_name in ["web_search", "search"]:
                    self.search_attempts += 1
                    
                    # 检查搜索结果质量和数据充分性
                    if tool_call.success:
                        # 检查是否已获得充分数据
                        if self._has_sufficient_search_data_from_result(tool_call.result, task):
                            # 提取关键信息并提供自然答案
                            step.observation = self._generate_natural_answer_from_search(tool_call.result, task)
                        elif self._is_low_quality_search_result(tool_call.result):
                            step.observation = f"{tool_call.result}\n\n注意：搜索结果未包含具体数据。如需继续，请考虑使用不同关键词或直接基于知识回答。"
                        else:
                            step.observation = tool_call.result
                    else:
                        step.observation = tool_call.error_message
                else:
                    # 确保观察结果完整，特别是搜索结果
                    if tool_call.success:
                        # 对总结工具的结果进行自然化处理
                        if tool_call.tool_name == "summarize" and "## 信息总结" in tool_call.result:
                            step.observation = self._naturalize_summary_result(tool_call.result)
                        else:
                            step.observation = tool_call.result
                    else:
                        step.observation = tool_call.error_message
            else:
                step.observation = "无法解析行动指令"
            
        except Exception as e:
            step.observation = f"步骤执行错误: {str(e)}"
        
        finally:
            step.duration = time.time() - start_time
            
            # 更新记忆
            self.memory.add_execution_step(step)
            self.memory.add_context(
                f"Step {step_number}: {step.thought[:100]}... -> {step.observation[:500]}..."
            )
        
        return step
    
    def _generate_response(self, task: str) -> str:
        """生成LLM响应"""
        
        # 动态获取优化配置
        dynamic_prompt_additions = ""
        if self.optimization_config:
            if "execution_mode" in self.optimization_config:
                dynamic_prompt_additions += f"- 当前执行模式: {self.optimization_config['execution_mode']} (质量优先 vs 效率优先)\n"
            if "quality_hint" in self.optimization_config:
                dynamic_prompt_additions += f"- 质量提示: {self.optimization_config['quality_hint']}\n"
        
        # 构建提示
        prompt = self.react_prompt_template.format(
            task=task,
            available_tools=self._format_available_tools(),
            execution_history=self.memory.get_context()
        )
        
        # 插入动态提示
        if dynamic_prompt_additions:
            prompt = prompt.replace("重要说明：", f"重要说明：\n{dynamic_prompt_additions}")
        
        try:
            # 获取动态Token限制
            max_tokens = self.optimization_config.get("token_limit", 1000) if self.optimization_config else 1000
            
            # 调用LLM（适配Qwen客户端）
            response = self.llm_client.chat.create(
                model="qwen-plus",
                messages=[
                    {"role": "system", "content": "你是一个使用ReAct模式的智能助手。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=max_tokens
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return f"LLM调用失败: {str(e)}"
    
    def _parse_response(self, response: str) -> Dict[str, Any]:
        """解析LLM响应"""
        parsed = {}
        
        # 提取思考部分（第一个Thought）
        thought_matches = re.findall(r'Thought:\s*(.*?)(?=Action:|Observation:|Final Answer:|Thought:|$)', response, re.DOTALL | re.IGNORECASE)
        if thought_matches:
            parsed["thought"] = thought_matches[0].strip()
        
        # 检查是否是最终答案
        final_answer_match = re.search(r'Final Answer:\s*(.*?)$', response, re.DOTALL | re.IGNORECASE)
        if final_answer_match:
            parsed["final_answer"] = final_answer_match.group(1).strip()
            return parsed
        
        # 首先提取行动输入
        action_input_match = re.search(r'Action Input:\s*(\{.*?\})', response, re.DOTALL | re.IGNORECASE)
        if action_input_match:
            try:
                action_input_str = action_input_match.group(1)
                parsed["action_input"] = json.loads(action_input_str)
            except json.JSONDecodeError:
                # 如果JSON解析失败，尝试简单的键值对提取
                parsed["action_input"] = self._parse_simple_input(action_input_match.group(1))
        
        # 提取行动部分 - 使用更简单的匹配
        action_match = re.search(r'Action:\s*(\w+)', response, re.IGNORECASE)
        if action_match:
            parsed["action"] = action_match.group(1).strip()
        
        return parsed
    
    def _parse_simple_input(self, input_str: str) -> Dict[str, str]:
        """简单的输入解析（当JSON解析失败时使用）"""
        # 移除花括号
        cleaned = input_str.strip('{}')
        
        # 简单的键值对提取
        pairs = {}
        for item in cleaned.split(','):
            if ':' in item:
                key, value = item.split(':', 1)
                key = key.strip().strip('"\'')
                value = value.strip().strip('"\'')
                pairs[key] = value
        
        return pairs
    
    def _format_available_tools(self) -> str:
        """格式化可用工具信息"""
        tools_info = []
        
        for tool_name, tool in self.tool_manager.tools.items():
            tool_info = f"• {tool_name}: {tool.description}\n"
            
            # 添加参数信息
            parameters = tool.get_parameters()
            if parameters:
                tool_info += "  参数:\n"
                for param_name, param_info in parameters.items():
                    required = "必需" if param_info.get("required", False) else "可选"
                    tool_info += f"    - {param_name} ({required}): {param_info.get('description', '无描述')}\n"
            
            tools_info.append(tool_info)
        
        return "\n".join(tools_info)
    
    def _naturalize_summary_result(self, summary_result: str) -> str:
        """将总结工具的结果自然化为用户友好的回答"""
        try:
            # 提取信息总结部分
            if "## 信息总结" in summary_result:
                # 提取编号列表
                lines = summary_result.split('\n')
                summary_points = []
                
                for line in lines:
                    line = line.strip()
                    # 匹配编号列表项
                    if re.match(r'^\d+\.\s+', line):
                        # 移除编号，保留内容
                        content = re.sub(r'^\d+\.\s+', '', line)
                        summary_points.append(content)
                
                if summary_points:
                    # 生成自然的回答
                    if len(summary_points) == 1:
                        return f"根据分析，{summary_points[0]}"
                    else:
                        natural_answer = "根据分析结果：\n"
                        for point in summary_points:
                            natural_answer += f"• {point}\n"
                        return natural_answer.strip()
            
            return summary_result
            
        except Exception:
            # 如果处理失败，返回原始结果
            return summary_result
    
    def _is_low_quality_search_result(self, search_result: str) -> bool:
        """检查搜索结果是否为低质量（缺乏具体数据）"""
        if not search_result:
            return True
            
        # 检查是否包含通用的搜索描述而缺乏具体数据
        low_quality_indicators = [
            "从DuckDuckGo获取的关于",
            "的网页搜索结果",
            "关于 " + ".*" + " 的搜索结果",
            "搜索结果:",
            "来源: https://duckduckgo.com"
        ]
        
        # 检查是否包含具体数据的指标
        data_indicators = [
            r'\d+万人',  # 人口数据
            r'\d+\.?\d*\s*万',  # 万为单位的数字
            r'\d+\.?\d*\s*平方公里',  # 面积数据
            r'\d{4}年',  # 年份
            r'\d+\.?\d*\s*亿',  # 亿为单位
            r'\d+,\d+',  # 带逗号的大数字
            r'约\s*\d+',  # 约多少
            r'大约\s*\d+',  # 大约多少
        ]
        
        # 如果包含低质量指标且不包含具体数据指标，则认为是低质量
        has_low_quality = any(indicator in search_result for indicator in low_quality_indicators)
        has_data = any(re.search(pattern, search_result) for pattern in data_indicators)
        
        return has_low_quality and not has_data
    
    def _generate_knowledge_based_answer(self, thought: str, task: str) -> str:
        """基于知识库生成回答"""
        try:
            # 构建知识库查询提示
            knowledge_prompt = f"""基于你的知识库，直接回答以下问题，不需要搜索：

问题：{task}

当前思考：{thought}

请提供一个完整、准确的答案，包含具体的数据和信息。如果涉及地理、人口、面积等数据，请提供你知道的最准确信息。

回答："""

            # 调用LLM获取知识库回答
            response = self.llm_client.chat.create(
                model="qwen-plus",
                messages=[
                    {"role": "user", "content": knowledge_prompt}
                ],
                temperature=0.1,
                max_tokens=500
            )
            
            answer = response.choices[0].message.content.strip()
            return answer
            
        except Exception as e:
            # 如果LLM调用失败，返回基本回答
            return f"抱歉，由于搜索功能暂时不可用，无法获取最新的具体数据。建议您查阅官方统计资料获取准确信息。"
    
    def is_task_complete(self, step: ExecutionStep) -> bool:
        """判断任务是否完成"""
        if not step.observation:
            return False
        
        # 检查是否包含完成标识
        completion_indicators = [
            "任务完成",
            "final answer",
            "最终答案", 
            "完成了",
            "结束",
            "已完成",
            "任务已完成"
        ]
        
        observation_lower = step.observation.lower()
        thought_lower = step.thought.lower() if step.thought else ""
        
        # 检查观察结果或思考过程中的完成标识
        has_completion_indicator = (
            any(indicator in observation_lower for indicator in completion_indicators) or
            any(indicator in thought_lower for indicator in completion_indicators)
        )
        
        # 特殊检查：如果思考过程明确表示任务已完成，立即返回True
        if "任务已经完成" in step.thought or "任务完成" in step.thought:
            return True
        
        # 检查是否通过知识库回退获得了完整答案
        if "搜索功能暂时受限，基于知识库回答" in step.observation:
            # 如果知识库提供了具体的数据答案，认为任务完成
            data_patterns = [
                r'\d+\.?\d*\s*平方公里',  # 面积数据
                r'\d+\.?\d*\s*万人',     # 人口数据  
                r'\d+\.?\d*\s*万',       # 万为单位的数字
                r'\d{4}年',              # 年份
                r'截至\d{4}年',          # 截至某年
            ]
            
            for pattern in data_patterns:
                if re.search(pattern, step.observation):
                    return True
        
        # 检查思考中是否表明任务已达成
        task_completion_thoughts = [
            "任务目标已达成",
            "已经获得了.*数据",
            "任务可以完成",
            "无需进一步操作",
            "已查到.*数据",
            "这是一个.*未定义的操作",
            "没有数学意义",
            "无法进行计算"
        ]
        
        for pattern in task_completion_thoughts:
            if re.search(pattern, step.thought):
                return True
        
        # 对于搜索任务，额外检查是否已获得足够信息
        if "搜索" in self.memory.agent_state.current_task:
            # 检查是否已获得问题所需的完整数据
            if self._has_sufficient_search_data(step, self.memory.agent_state.current_task):
                return True
                
            # 检查最终答案是否包含具体信息（长度检查）
            if has_completion_indicator:
                if "任务完成:" in step.observation:
                    answer_content = step.observation.split("任务完成:")[-1].strip()
                    # 如果答案内容足够详细（超过50个字符），认为任务完成
                    return len(answer_content) > 50
                elif len(step.observation) > 50:
                    # 如果观察结果足够详细且有完成标识，认为任务完成
                    return True
        
        return has_completion_indicator
    
    def _has_sufficient_search_data(self, step: ExecutionStep, task: str) -> bool:
        """检查是否已获得问题所需的充分数据"""
        observation = step.observation
        task_lower = task.lower()
        
        # 针对不同类型的查询检查数据充分性
        required_data_found = 0
        total_required = 0
        
        # 面积和人口查询
        if "面积" in task_lower and "人口" in task_lower:
            total_required = 2
            # 检查面积数据
            if re.search(r'\d+\.?\d*\s*平方公里', observation) or re.search(r'\d+\.?\d*km²', observation):
                required_data_found += 1
            # 检查人口数据  
            if (re.search(r'\d+\.?\d*万人', observation) or 
                re.search(r'人口.*?\d+\.?\d*万', observation) or
                re.search(r'常住人口\d+\.?\d*万', observation) or
                re.search(r'\d+\.?\d*万.*人口', observation)):
                required_data_found += 1
        
        # 单独面积查询
        elif "面积" in task_lower:
            total_required = 1
            if re.search(r'\d+\.?\d*\s*平方公里', observation):
                required_data_found += 1
        
        # 单独人口查询
        elif "人口" in task_lower:
            total_required = 1
            if re.search(r'\d+\.?\d*万人', observation) or re.search(r'人口.*?\d+\.?\d*万', observation):
                required_data_found += 1
        
        # 距离和时间查询（如高铁路线）
        elif "距离" in task_lower and "时间" in task_lower:
            total_required = 2
            if re.search(r'\d+\.?\d*公里', observation):
                required_data_found += 1
            if re.search(r'\d+\.?\d*小时', observation) or re.search(r'\d+\.?\d*分钟', observation):
                required_data_found += 1
        
        # 检查是否获得了足够的数据
        if total_required > 0 and required_data_found >= total_required:
            return True
        
        # 检查是否观察结果已经很详细且包含多个具体数据点
        if len(observation) > 100:
            data_indicators = [
                r'\d+\.?\d*万人',      # 人口数据
                r'\d+\.?\d*平方公里',   # 面积数据
                r'\d{4}年',            # 年份
                r'\d+\.?\d*公里',      # 距离
                r'\d+\.?\d*小时',      # 时间
                r'\d+\.?\d*分钟',      # 时间
                r'\d+\.?\d*亿',        # 亿为单位
            ]
            
            data_count = sum(1 for pattern in data_indicators if re.search(pattern, observation))
            # 如果包含2个或以上数据指标，认为数据充分
            if data_count >= 2:
                return True
        
        return False
    
    def _has_sufficient_search_data_from_result(self, search_result: str, task: str) -> bool:
        """检查搜索结果是否包含任务所需的充分数据"""
        task_lower = task.lower()
        
        # 面积和人口查询
        if "面积" in task_lower and "人口" in task_lower:
            has_area = bool(re.search(r'\d+\.?\d*\s*平方公里', search_result) or 
                           re.search(r'\d+\.?\d*km²', search_result))
            has_population = bool(re.search(r'\d+\.?\d*万人', search_result) or 
                                 re.search(r'人口.*?\d+\.?\d*万', search_result) or
                                 re.search(r'常住人口\d+\.?\d*万', search_result))
            return has_area and has_population
        
        # 单独面积查询
        elif "面积" in task_lower:
            return bool(re.search(r'\d+\.?\d*\s*平方公里', search_result))
        
        # 单独人口查询
        elif "人口" in task_lower:
            return bool(re.search(r'\d+\.?\d*万人', search_result) or 
                       re.search(r'人口.*?\d+\.?\d*万', search_result))
        
        return False
    
    def _generate_natural_answer_from_search(self, search_result: str, task: str) -> str:
        """从搜索结果生成自然的答案"""
        task_lower = task.lower()
        
        # 提取面积数据
        area_match = re.search(r'(\d+\.?\d*)\s*平方公里', search_result)
        area_km2_match = re.search(r'(\d+\.?\d*)\s*km²', search_result)
        
        # 提取人口数据 - 更精确的匹配
        population_matches = []
        
        # 直接匹配"常住人口XXXX万人"
        direct_matches = re.findall(r'常住人口(\d+\.?\d*)万人', search_result)
        population_matches.extend(direct_matches)
        
        # 匹配"人口XXXX万人"
        context_matches = re.findall(r'人口.*?(\d+\.?\d*)万', search_result)
        population_matches.extend(context_matches)
        
        # 匹配"XXXX万人"（在人口相关上下文中）
        if '人口' in search_result:
            general_matches = re.findall(r'(\d+\.?\d*)万人', search_result)
            population_matches.extend(general_matches)
        
        area_value = None
        population_value = None
        
        if area_match:
            area_value = area_match.group(1)
        elif area_km2_match:
            area_value = area_km2_match.group(1)
        
        # 选择最合适的人口数据
        if population_matches:
            # 去重并选择最合理的数值（避免异常大的数字）
            unique_populations = list(set(population_matches))
            valid_populations = [p for p in unique_populations if 10 <= float(p) <= 5000]  # 合理的人口范围（10万-5000万）
            if valid_populations:
                population_value = max(valid_populations, key=float)
            elif unique_populations:
                population_value = unique_populations[0]
        
        # 生成自然答案
        city_name = self._extract_city_from_task(task)
        if "面积" in task_lower and "人口" in task_lower:
            if area_value and population_value:
                return f"根据最新数据，{city_name}总面积为{area_value}平方公里，常住人口为{population_value}万人。"
        elif "面积" in task_lower and area_value:
            return f"{city_name}总面积为{area_value}平方公里。"
        elif "人口" in task_lower and population_value:
            return f"{city_name}常住人口为{population_value}万人。"
        
        # 如果无法提取具体数据，返回原结果
        return search_result
    
    def _extract_city_from_task(self, task: str) -> str:
        """从任务中提取城市名称"""
        if "北京" in task:
            return "北京市"
        elif "上海" in task:
            return "上海市"
        elif "广州" in task:
            return "广州市"
        elif "深圳" in task:
            return "深圳市"
        return ""
    
    def get_execution_summary(self) -> Dict[str, Any]:
        """获取执行摘要"""
        recent_steps = self.memory.get_recent_steps(5)
        
        return {
            "total_steps": len(self.memory.execution_steps),
            "recent_thoughts": [step.thought[:100] + "..." if len(step.thought) > 100 else step.thought 
                             for step in recent_steps],
            "tool_usage": self.memory.get_tool_usage_history(),
            "average_step_duration": sum(step.duration for step in recent_steps) / len(recent_steps) if recent_steps else 0,
            "current_state": self.memory.agent_state.to_dict()
        }
