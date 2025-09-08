"""支持流式输出的Agent实现"""
import asyncio
import json
from typing import Dict, Any, Optional, AsyncGenerator
from datetime import datetime

from .agent import Agent
from .models import ExecutionStep


class StreamingAgent(Agent):
    """支持流式输出的Agent"""
    
    def __init__(self, llm_client, max_steps: int = 10):
        super().__init__(llm_client, max_steps)
        self.streaming_callback = None
        self.current_execution_id = None
    
    def set_streaming_callback(self, callback):
        """设置流式输出回调函数"""
        self.streaming_callback = callback
    
    async def execute_task_streaming(self, task: str) -> AsyncGenerator[Dict[str, Any], None]:
        """执行任务并生成流式输出"""
        import uuid
        self.current_execution_id = str(uuid.uuid4())
        
        # 发送开始事件
        yield {
            "type": "start",
            "execution_id": self.current_execution_id,
            "task": task,
            "timestamp": datetime.now().isoformat()
        }
        
        # 创建新的执行轨迹
        self.current_trace = self._create_new_trace(task)
        
        try:
            # 执行ReAct循环
            for step_num in range(1, self.max_steps + 1):
                # 发送步骤开始事件
                yield {
                    "type": "step_start",
                    "step_number": step_num,
                    "timestamp": datetime.now().isoformat()
                }
                
                # 执行单步
                step = self.react_engine.execute_step(task, step_num)
                self.current_trace.steps.append(step)
                
                # 发送思考事件
                yield {
                    "type": "reasoning",
                    "step_number": step_num,
                    "content": step.thought,
                    "timestamp": step.timestamp.isoformat()
                }
                
                # 发送行动事件
                if step.action:
                    yield {
                        "type": "acting",
                        "step_number": step_num,
                        "tool_name": step.action.tool_name,
                        "parameters": step.action.parameters,
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    # 发送工具执行结果
                    yield {
                        "type": "tool_result",
                        "step_number": step_num,
                        "success": step.action.success,
                        "result": step.action.result if step.action.success else step.action.error_message,
                        "duration": step.action.duration,
                        "timestamp": datetime.now().isoformat()
                    }
                
                # 发送观察事件
                yield {
                    "type": "observing",
                    "step_number": step_num,
                    "content": step.observation,
                    "timestamp": datetime.now().isoformat()
                }
                
                # 检查是否完成
                if self.react_engine.is_task_complete(step):
                    self.current_trace.success = True
                    # 清理最终结果
                    final_result = step.observation
                    if final_result.startswith("任务完成: "):
                        final_result = final_result[5:].strip()
                    self.current_trace.final_result = final_result
                    
                    # 发送完成事件
                    yield {
                        "type": "complete",
                        "success": True,
                        "final_result": final_result,
                        "total_steps": len(self.current_trace.steps),
                        "total_duration": sum(s.duration for s in self.current_trace.steps),
                        "timestamp": datetime.now().isoformat()
                    }
                    break
                
                # 检查是否需要中止
                if self._should_abort(step):
                    self.current_trace.final_result = f"执行中止: {step.observation}"
                    
                    yield {
                        "type": "abort",
                        "reason": step.observation,
                        "total_steps": len(self.current_trace.steps),
                        "timestamp": datetime.now().isoformat()
                    }
                    break
                    
                # 添加小延迟以模拟真实的思考时间
                await asyncio.sleep(0.5)
            
            else:
                # 达到最大步数限制
                self.current_trace.final_result = f"达到最大步数限制({self.max_steps})，任务未完成"
                
                yield {
                    "type": "timeout",
                    "max_steps": self.max_steps,
                    "total_steps": len(self.current_trace.steps),
                    "timestamp": datetime.now().isoformat()
                }
        
        except Exception as e:
            self.current_trace.final_result = f"执行异常: {str(e)}"
            
            yield {
                "type": "error",
                "error": str(e),
                "total_steps": len(self.current_trace.steps),
                "timestamp": datetime.now().isoformat()
            }
        
        finally:
            # 完成执行
            self._finalize_trace()
            self.memory.update_state(is_running=False)
            
            yield {
                "type": "end",
                "execution_id": self.current_execution_id,
                "timestamp": datetime.now().isoformat()
            }
    
    def _create_new_trace(self, task: str):
        """创建新的执行轨迹"""
        from .models import ExecutionTrace
        from datetime import datetime
        
        return ExecutionTrace(
            task=task,
            start_time=datetime.now()
        )
