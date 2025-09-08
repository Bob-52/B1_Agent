"""Qwen-Plus模型客户端实现"""
import json
import requests
from typing import Dict, List, Any, Optional


class QwenPlusClient:
    """Qwen-Plus模型客户端"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        # 创建兼容OpenAI接口的chat属性
        self.chat = self.ChatCompletions(self)
    
    class ChatCompletions:
        """兼容OpenAI chat.completions接口"""
        
        def __init__(self, client):
            self.client = client
        
        def create(self, model: str = "qwen-plus", messages: List[Dict] = None, 
                  temperature: float = 0.7, max_tokens: int = 1000, **kwargs):
            """创建聊天完成请求"""
            if messages is None:
                messages = []
            
            # 转换消息格式为Qwen格式
            qwen_messages = []
            for msg in messages:
                qwen_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
            
            # 构建请求数据
            request_data = {
                "model": model,
                "input": {
                    "messages": qwen_messages
                },
                "parameters": {
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "top_p": kwargs.get("top_p", 0.8),
                    "repetition_penalty": kwargs.get("repetition_penalty", 1.1)
                }
            }
            
            try:
                response = requests.post(
                    self.client.base_url,
                    headers=self.client.headers,
                    json=request_data,
                    timeout=30
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return self._format_response(result)
                else:
                    error_msg = f"API调用失败: {response.status_code} - {response.text}"
                    return self._create_error_response(error_msg)
                    
            except requests.exceptions.Timeout:
                return self._create_error_response("API调用超时")
            except requests.exceptions.RequestException as e:
                return self._create_error_response(f"网络请求错误: {str(e)}")
            except Exception as e:
                return self._create_error_response(f"未知错误: {str(e)}")
        
        def _format_response(self, result: Dict) -> 'QwenResponse':
            """格式化响应为兼容OpenAI的格式"""
            if result.get("output") and result["output"].get("text"):
                content = result["output"]["text"]
            else:
                content = "抱歉，我无法生成回复。"
            
            return QwenResponse(content, result)
        
        def _create_error_response(self, error_msg: str) -> 'QwenResponse':
            """创建错误响应"""
            return QwenResponse(f"错误: {error_msg}", {"error": error_msg})


class QwenResponse:
    """Qwen响应对象，兼容OpenAI响应格式"""
    
    def __init__(self, content: str, raw_response: Dict):
        self.choices = [QwenChoice(content)]
        self.raw_response = raw_response
        
        # 提取使用统计信息
        usage = raw_response.get("usage", {})
        self.usage = {
            "prompt_tokens": usage.get("input_tokens", 0),
            "completion_tokens": usage.get("output_tokens", 0),
            "total_tokens": usage.get("total_tokens", 0)
        }


class QwenChoice:
    """Qwen选择对象"""
    
    def __init__(self, content: str):
        self.message = QwenMessage(content)
        self.finish_reason = "stop"
        self.index = 0


class QwenMessage:
    """Qwen消息对象"""
    
    def __init__(self, content: str):
        self.content = content
        self.role = "assistant"


def create_qwen_client(api_key: str) -> QwenPlusClient:
    """创建Qwen-Plus客户端实例"""
    if not api_key or not api_key.startswith("sk-"):
        raise ValueError("无效的API密钥格式")
    
    return QwenPlusClient(api_key)


# 测试函数
def test_qwen_client():
    """测试Qwen客户端功能"""
    api_key = "sk-cc5fd05959ce4dacaba4014612582dab"
    
    try:
        client = create_qwen_client(api_key)
        
        # 测试简单对话
        messages = [
            {"role": "user", "content": "你好，请简单介绍一下你自己。"}
        ]
        
        response = client.chat.create(
            model="qwen-plus",
            messages=messages,
            temperature=0.7,
            max_tokens=500
        )
        
        print("✅ Qwen-Plus API测试成功")
        print(f"回复: {response.choices[0].message.content}")
        print(f"Token使用: {response.usage}")
        
        return True
        
    except Exception as e:
        print(f"❌ Qwen-Plus API测试失败: {str(e)}")
        return False


if __name__ == "__main__":
    test_qwen_client()
