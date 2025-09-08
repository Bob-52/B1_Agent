"""真实网络搜索工具 - Tavily Search API版本"""
import requests
import json
import time
from typing import Dict, Any, List, Optional
from .base_tool import BaseTool, ToolResult


class WebSearchTool(BaseTool):
    """基于Tavily Search API的真实网络搜索工具"""
    
    def __init__(self, config: Dict[str, str] = None):
        super().__init__(
            name="web_search",
            description="真实的互联网搜索，使用Tavily Search API获取最新的网络信息"
        )
        
        self.config = config or {}
        
        # Tavily API配置
        self.tavily_api_key = self.config.get("tavily_api_key", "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")
        self.tavily_base_url = "https://api.tavily.com/search"
        
        # 检查API可用性
        self.is_tavily_available = bool(self.tavily_api_key and self.tavily_api_key.startswith("tvly-"))
    
    def get_parameters(self) -> Dict[str, Any]:
        """获取参数定义"""
        return {
            "query": {
                "type": "string",
                "description": "搜索查询关键词",
                "required": True
            },
            "max_results": {
                "type": "integer",
                "description": "最大返回结果数量",
                "required": False,
                "default": 5
            }
        }
    
    def execute(self, **kwargs) -> ToolResult:
        """执行真实搜索操作"""
        self._increment_usage()
        
        query = kwargs.get("query", "")
        max_results = kwargs.get("max_results", 5)
        
        if not query:
            return ToolResult(
                success=False,
                result="",
                error_message="搜索查询不能为空"
            )
        
        # 使用Tavily Search API
        if self.is_tavily_available:
            try:
                print(f"使用Tavily Search API搜索...")
                results, answer = self._search_with_tavily(query, max_results)
                
                if (results and len(results) > 0) or answer:
                    result_text = f"搜索关键词: {query}\n"
                    result_text += f"搜索引擎: Tavily Search\n\n"
                    
                    if answer:
                        result_text += f"**智能答案**: {answer}\n\n"
                    
                    if results:
                        result_text += "搜索结果:\n"
                        for i, result in enumerate(results, 1):
                            result_text += f"{i}. {result['title']}\n"
                            result_text += f"   {result['snippet']}\n"
                            result_text += f"   来源: {result['url']}\n\n"
                    
                    print(f"✓ Tavily Search搜索成功，返回 {len(results)} 个结果")
                    
                    return ToolResult(
                        success=True,
                        result=result_text,
                        metadata={
                            "query": query,
                            "search_engine": "tavily",
                            "results_count": len(results),
                            "has_answer": bool(answer),
                            "search_type": "tavily_web_search"
                        }
                    )
                else:
                    print(f"⚠ Tavily Search未返回有效结果")
                    # 如果结果为空，也返回错误
                    return ToolResult(
                        success=False,
                        result="",
                        error_message="Tavily Search未返回有效结果"
                    )
                    
            except Exception as e:
                error_msg = str(e)
                print(f"✗ Tavily Search搜索失败: {error_msg}")
                
                return ToolResult(
                    success=False,
                    result="",
                    error_message=f"Tavily Search搜索失败: {error_msg}"
                )
        else:
            return ToolResult(
                success=False,
                result="",
                error_message="Tavily Search API未配置或API密钥无效"
            )
    
    def _search_with_tavily(self, query: str, max_results: int) -> List[Dict]:
        """使用Tavily Search API进行搜索"""
        try:
            # 构建请求数据
            request_data = {
                "api_key": self.tavily_api_key,
                "query": query,
                "search_depth": "advanced",  # 使用advanced模式获取更详细的结果
                "include_answer": True,
                "include_raw_content": False,
                "max_results": max_results,
                "include_images": False
            }
            
            # 发送POST请求
            response = requests.post(
                self.tavily_base_url,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.tavily_api_key}"
                },
                json=request_data,
                timeout=15
            )
            
            if response.status_code == 200:
                data = response.json()
                results = []
                
                # 提取搜索结果
                for result in data.get("results", []):
                    results.append({
                        "title": result.get("title", ""),
                        "snippet": result.get("content", ""), # Tavily的content字段是摘要
                        "url": result.get("url", ""),
                        "score": result.get("score", 0.0)
                    })
                
                return results[:max_results], data.get("answer", "")
                
            elif response.status_code == 401:
                raise Exception("API密钥无效或未授权")
            elif response.status_code == 429:
                raise Exception("API调用次数超限，请稍后重试")
            else:
                raise Exception(f"API调用失败，状态码: {response.status_code}")
                
        except requests.exceptions.Timeout:
            raise Exception("请求超时")
        except requests.exceptions.RequestException as e:
            raise Exception(f"网络请求错误: {str(e)}")
        except Exception as e:
            raise Exception(f"搜索过程中发生错误: {str(e)}")
    
    def get_api_status(self) -> Dict[str, Any]:
        """获取API状态信息"""
        return {
            "tavily_configured": self.is_tavily_available,
            "api_key_valid": bool(self.tavily_api_key and self.tavily_api_key.startswith("tvly-")),
            "usage_count": self.usage_count,
            "search_engine": "Tavily Search"
        }


def test_web_search():
    """测试Tavily搜索功能"""
    print("测试Tavily Search API功能")
    print("=" * 40)
    
    search_tool = WebSearchTool()
    
    # 显示API状态
    status = search_tool.get_api_status()
    print(f"API状态: {status}")
    
    # 测试搜索
    test_queries = ["北京人口", "Python编程语言"]
    
    for query in test_queries:
        print(f"\n测试搜索: {query}")
        result = search_tool.execute(query=query, max_results=3)
        
        if result.success:
            print("✓ 搜索成功!")
            print("结果预览:")
            lines = result.result.split('\n')
            for line in lines[:10]:  # 显示前10行
                print(f"  {line}")
            if len(lines) > 10:
                print("  ...")
        else:
            print(f"✗ 搜索失败: {result.error_message}")
    
    return True


if __name__ == "__main__":
    test_web_search()
