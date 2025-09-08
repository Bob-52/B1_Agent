"""执行轨迹追踪器"""
import json
import time
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import ExecutionTrace, ExecutionStep
from config import get_settings


class ExecutionTracer:
    """执行轨迹追踪器"""
    
    def __init__(self):
        self.settings = get_settings()
        self.current_trace: Optional[ExecutionTrace] = None
        self.traces_history: List[ExecutionTrace] = []
        
        # 确保数据目录存在
        self.data_dir = Path(self.settings.data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        self.traces_file = self.data_dir / "execution_traces.json"
    
    def start_trace(self, task: str) -> str:
        """开始新的轨迹追踪"""
        self.current_trace = ExecutionTrace(
            task=task,
            start_time=datetime.now()
        )
        
        print(f"开始追踪执行轨迹: {self.current_trace.trace_id}")
        return self.current_trace.trace_id
    
    def record_step(self, step: ExecutionStep) -> None:
        """记录执行步骤"""
        if not self.current_trace:
            raise ValueError("没有活跃的轨迹追踪")
        
        self.current_trace.steps.append(step)
        
        # 实时保存（可选，用于调试）
        if self.settings.debug:
            self._save_current_trace()
    
    def end_trace(self, final_result: str = "", success: bool = False) -> ExecutionTrace:
        """结束轨迹追踪"""
        if not self.current_trace:
            raise ValueError("没有活跃的轨迹追踪")
        
        self.current_trace.end_time = datetime.now()
        self.current_trace.final_result = final_result
        self.current_trace.success = success
        
        # 计算统计信息
        self._calculate_trace_stats()
        
        # 保存轨迹
        self._save_trace(self.current_trace)
        
        # 添加到历史记录
        self.traces_history.append(self.current_trace)
        
        completed_trace = self.current_trace
        self.current_trace = None
        
        print(f"轨迹追踪完成: {completed_trace.trace_id}")
        return completed_trace
    
    def get_current_trace(self) -> Optional[ExecutionTrace]:
        """获取当前轨迹"""
        return self.current_trace
    
    def get_trace_by_id(self, trace_id: str) -> Optional[ExecutionTrace]:
        """根据ID获取轨迹"""
        # 首先检查当前轨迹
        if self.current_trace and self.current_trace.trace_id == trace_id:
            return self.current_trace
        
        # 检查历史记录
        for trace in self.traces_history:
            if trace.trace_id == trace_id:
                return trace
        
        # 从文件加载
        return self._load_trace_from_file(trace_id)
    
    def get_all_traces(self) -> List[ExecutionTrace]:
        """获取所有轨迹"""
        all_traces = self.traces_history.copy()
        
        # 加载文件中的轨迹
        file_traces = self._load_all_traces_from_file()
        
        # 合并并去重
        trace_ids = {trace.trace_id for trace in all_traces}
        for trace in file_traces:
            if trace.trace_id not in trace_ids:
                all_traces.append(trace)
        
        # 按时间排序
        all_traces.sort(key=lambda t: t.start_time, reverse=True)
        return all_traces
    
    def get_trace_summary(self, trace_id: str = None) -> Dict[str, Any]:
        """获取轨迹摘要"""
        trace = self.current_trace if trace_id is None else self.get_trace_by_id(trace_id)
        
        if not trace:
            return {"error": "轨迹不存在"}
        
        return {
            "trace_id": trace.trace_id,
            "task": trace.task,
            "start_time": trace.start_time.isoformat(),
            "end_time": trace.end_time.isoformat() if trace.end_time else None,
            "duration": trace.total_duration,
            "steps_count": len(trace.steps),
            "success": trace.success,
            "final_result": trace.final_result[:200] + "..." if len(trace.final_result) > 200 else trace.final_result,
            "tokens_used": trace.total_tokens,
            "tool_usage": self._analyze_tool_usage(trace)
        }
    
    def _calculate_trace_stats(self) -> None:
        """计算轨迹统计信息"""
        if not self.current_trace:
            return
        
        trace = self.current_trace
        
        # 计算总时长
        if trace.start_time and trace.end_time:
            trace.total_duration = (trace.end_time - trace.start_time).total_seconds()
        
        # 计算总步数
        trace.total_steps = len(trace.steps)
        
        # 计算总Token数（模拟）
        trace.total_tokens = sum(step.tokens_used for step in trace.steps)
        
        # 添加分析元数据
        trace.metadata.update({
            "avg_step_duration": sum(step.duration for step in trace.steps) / len(trace.steps) if trace.steps else 0,
            "tool_usage_stats": self._analyze_tool_usage(trace),
            "error_count": sum(1 for step in trace.steps if step.action and not step.action.success),
            "thought_lengths": [len(step.thought) for step in trace.steps]
        })
    
    def _analyze_tool_usage(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """分析工具使用情况"""
        tool_usage = {}
        tool_success = {}
        
        for step in trace.steps:
            if step.action:
                tool_name = step.action.tool_name
                
                # 使用次数统计
                tool_usage[tool_name] = tool_usage.get(tool_name, 0) + 1
                
                # 成功率统计
                if tool_name not in tool_success:
                    tool_success[tool_name] = {"success": 0, "total": 0}
                
                tool_success[tool_name]["total"] += 1
                if step.action.success:
                    tool_success[tool_name]["success"] += 1
        
        # 计算成功率
        for tool_name in tool_success:
            stats = tool_success[tool_name]
            stats["success_rate"] = stats["success"] / stats["total"] if stats["total"] > 0 else 0
        
        return {
            "usage_count": tool_usage,
            "success_stats": tool_success,
            "total_tool_calls": sum(tool_usage.values()),
            "unique_tools_used": len(tool_usage)
        }
    
    def _save_trace(self, trace: ExecutionTrace) -> None:
        """保存轨迹到文件"""
        try:
            traces_data = []
            
            # 加载现有数据
            if self.traces_file.exists():
                with open(self.traces_file, 'r', encoding='utf-8') as f:
                    traces_data = json.load(f)
            
            # 添加新轨迹
            traces_data.append(self._trace_to_dict(trace))
            
            # 保存回文件
            with open(self.traces_file, 'w', encoding='utf-8') as f:
                json.dump(traces_data, f, ensure_ascii=False, indent=2, default=str)
                
        except Exception as e:
            print(f"保存轨迹失败: {str(e)}")
    
    def _save_current_trace(self) -> None:
        """保存当前轨迹（用于实时保存）"""
        if not self.current_trace:
            return
        
        temp_file = self.data_dir / f"current_trace_{self.current_trace.trace_id}.json"
        try:
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(self._trace_to_dict(self.current_trace), f, 
                         ensure_ascii=False, indent=2, default=str)
        except Exception as e:
            print(f"保存当前轨迹失败: {str(e)}")
    
    def _trace_to_dict(self, trace: ExecutionTrace) -> Dict[str, Any]:
        """将轨迹转换为字典"""
        return {
            "trace_id": trace.trace_id,
            "task": trace.task,
            "start_time": trace.start_time.isoformat(),
            "end_time": trace.end_time.isoformat() if trace.end_time else None,
            "steps": [self._step_to_dict(step) for step in trace.steps],
            "final_result": trace.final_result,
            "success": trace.success,
            "total_duration": trace.total_duration,
            "total_tokens": trace.total_tokens,
            "total_steps": trace.total_steps,
            "metadata": trace.metadata
        }
    
    def _step_to_dict(self, step: ExecutionStep) -> Dict[str, Any]:
        """将步骤转换为字典"""
        return {
            "step_id": step.step_id,
            "step_number": step.step_number,
            "timestamp": step.timestamp.isoformat(),
            "thought": step.thought,
            "action": {
                "tool_name": step.action.tool_name,
                "parameters": step.action.parameters,
                "result": step.action.result,
                "success": step.action.success,
                "error_message": step.action.error_message,
                "duration": step.action.duration
            } if step.action else None,
            "observation": step.observation,
            "duration": step.duration,
            "tokens_used": step.tokens_used,
            "agent_state": step.agent_state,
            "context": step.context
        }
    
    def _load_trace_from_file(self, trace_id: str) -> Optional[ExecutionTrace]:
        """从文件加载特定轨迹"""
        try:
            if not self.traces_file.exists():
                return None
            
            with open(self.traces_file, 'r', encoding='utf-8') as f:
                traces_data = json.load(f)
            
            for trace_data in traces_data:
                if trace_data.get("trace_id") == trace_id:
                    return self._dict_to_trace(trace_data)
            
            return None
            
        except Exception as e:
            print(f"加载轨迹失败: {str(e)}")
            return None
    
    def _load_all_traces_from_file(self) -> List[ExecutionTrace]:
        """从文件加载所有轨迹"""
        try:
            if not self.traces_file.exists():
                return []
            
            with open(self.traces_file, 'r', encoding='utf-8') as f:
                traces_data = json.load(f)
            
            return [self._dict_to_trace(trace_data) for trace_data in traces_data]
            
        except Exception as e:
            print(f"加载轨迹历史失败: {str(e)}")
            return []
    
    def _dict_to_trace(self, trace_data: Dict[str, Any]) -> ExecutionTrace:
        """将字典转换为轨迹对象"""
        # 这里需要实现从字典到ExecutionTrace对象的转换
        # 为了简化，这里返回一个基本的实现
        trace = ExecutionTrace(
            task=trace_data.get("task", ""),
            start_time=datetime.fromisoformat(trace_data.get("start_time", datetime.now().isoformat())),
            final_result=trace_data.get("final_result", ""),
            success=trace_data.get("success", False),
            total_duration=trace_data.get("total_duration", 0),
            total_tokens=trace_data.get("total_tokens", 0),
            total_steps=trace_data.get("total_steps", 0),
            metadata=trace_data.get("metadata", {})
        )
        
        trace.trace_id = trace_data.get("trace_id", trace.trace_id)
        if trace_data.get("end_time"):
            trace.end_time = datetime.fromisoformat(trace_data["end_time"])
        
        return trace
