"""真实网络搜索工具实现"""
import requests
import json
import time
from typing import Dict, Any, List, Optional
from .base_tool import BaseTool, ToolResult


class RealSearchTool(BaseTool):
    """真实网络搜索工具"""
    
    def __init__(self, search_config: Dict[str, str] = None):
        super().__init__(
            name="real_search",
            description="真实的互联网搜索，支持多个搜索引擎API"
        )
        
        # 搜索API配置
        self.config = search_config or {}
        self.available_apis = self._check_available_apis()
        
        if not self.available_apis:
            print("警告: 未配置任何搜索API，将使用DuckDuckGo免费搜索")
    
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
            },
            "search_engine": {
                "type": "string",
                "description": "指定搜索引擎: google, bing, duckduckgo, serpapi",
                "required": False,
                "default": "auto"
            }
        }
    
    def execute(self, **kwargs) -> ToolResult:
        """执行真实搜索操作"""
        self._increment_usage()
        
        query = kwargs.get("query", "")
        max_results = kwargs.get("max_results", 5)
        search_engine = kwargs.get("search_engine", "auto")
        
        if not query:
            return ToolResult(
                success=False,
                result="",
                error_message="搜索查询不能为空"
            )
        
        try:
            # 选择搜索引擎
            if search_engine == "auto":
                search_engine = self._select_best_api()
            
            # 执行搜索
            search_results = self._perform_search(query, max_results, search_engine)
            
            if search_results:
                result_text = f"搜索关键词: {query}\n"
                result_text += f"搜索引擎: {search_engine}\n\n"
                result_text += "搜索结果:\n"
                
                for i, result in enumerate(search_results, 1):
                    result_text += f"{i}. {result['title']}\n"
                    result_text += f"   {result['snippet']}\n"
                    result_text += f"   来源: {result['url']}\n\n"
                
                return ToolResult(
                    success=True,
                    result=result_text,
                    metadata={
                        "query": query,
                        "search_engine": search_engine,
                        "results_count": len(search_results),
                        "search_type": "real_web_search"
                    }
                )
            else:
                return ToolResult(
                    success=False,
                    result="",
                    error_message="未找到相关搜索结果"
                )
                
        except Exception as e:
            return ToolResult(
                success=False,
                result="",
                error_message=f"搜索过程中发生错误: {str(e)}"
            )
    
    def _check_available_apis(self) -> List[str]:
        """检查可用的搜索API"""
        available = []
        
        # 检查Google Custom Search API
        if self.config.get("google_api_key") and self.config.get("google_search_engine_id"):
            available.append("google")
        
        # 检查Bing Search API
        if self.config.get("bing_api_key"):
            available.append("bing")
        
        # 检查SerpAPI
        if self.config.get("serpapi_key"):
            available.append("serpapi")
        
        # DuckDuckGo总是可用（免费）
        available.append("duckduckgo")
        
        return available
    
    def _select_best_api(self) -> str:
        """选择最佳的搜索API"""
        # 优先级：Google > SerpAPI > Bing > DuckDuckGo
        if "google" in self.available_apis:
            return "google"
        elif "serpapi" in self.available_apis:
            return "serpapi"
        elif "bing" in self.available_apis:
            return "bing"
        else:
            return "duckduckgo"
    
    def _perform_search(self, query: str, max_results: int, search_engine: str) -> List[Dict]:
        """执行具体的搜索操作"""
        if search_engine == "google":
            return self._search_google(query, max_results)
        elif search_engine == "bing":
            return self._search_bing(query, max_results)
        elif search_engine == "serpapi":
            return self._search_serpapi(query, max_results)
        elif search_engine == "duckduckgo":
            return self._search_duckduckgo(query, max_results)
        else:
            raise ValueError(f"不支持的搜索引擎: {search_engine}")
    
    def _search_google(self, query: str, max_results: int) -> List[Dict]:
        """Google Custom Search API搜索"""
        api_key = self.config.get("google_api_key")
        search_engine_id = self.config.get("google_search_engine_id")
        
        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            "key": api_key,
            "cx": search_engine_id,
            "q": query,
            "num": min(max_results, 10)  # Google API最多支持10个结果
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        results = []
        
        for item in data.get("items", []):
            results.append({
                "title": item.get("title", ""),
                "snippet": item.get("snippet", ""),
                "url": item.get("link", "")
            })
        
        return results[:max_results]
    
    def _search_bing(self, query: str, max_results: int) -> List[Dict]:
        """Bing Search API搜索"""
        api_key = self.config.get("bing_api_key")
        endpoint = self.config.get("bing_endpoint", "https://api.bing.microsoft.com/v7.0/search")
        
        headers = {"Ocp-Apim-Subscription-Key": api_key}
        params = {
            "q": query,
            "count": min(max_results, 50),
            "mkt": "zh-CN"
        }
        
        response = requests.get(endpoint, headers=headers, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        results = []
        
        for item in data.get("webPages", {}).get("value", []):
            results.append({
                "title": item.get("name", ""),
                "snippet": item.get("snippet", ""),
                "url": item.get("url", "")
            })
        
        return results[:max_results]
    
    def _search_serpapi(self, query: str, max_results: int) -> List[Dict]:
        """SerpAPI搜索"""
        api_key = self.config.get("serpapi_key")
        
        url = "https://serpapi.com/search.json"
        params = {
            "q": query,
            "api_key": api_key,
            "engine": "google",
            "num": min(max_results, 10),
            "hl": "zh-cn",
            "gl": "cn"
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        results = []
        
        for item in data.get("organic_results", []):
            results.append({
                "title": item.get("title", ""),
                "snippet": item.get("snippet", ""),
                "url": item.get("link", "")
            })
        
        return results[:max_results]
    
    def _search_duckduckgo(self, query: str, max_results: int) -> List[Dict]:
        """DuckDuckGo搜索 (免费)"""
        try:
            # 尝试使用duckduckgo-search库
            from duckduckgo_search import DDGS
            
            ddgs = DDGS()
            results = []
            search_results = list(ddgs.text(query, max_results=max_results))
            
            for result in search_results:
                results.append({
                    "title": result.get("title", ""),
                    "snippet": result.get("body", ""),
                    "url": result.get("href", "")
                })
            
            return results
                
        except ImportError:
            # 如果没有安装duckduckgo-search库，使用备用方案
            return self._search_duckduckgo_fallback(query, max_results)
        except Exception as e:
            print(f"DuckDuckGo搜索失败: {str(e)}")
            return []
    
    def _search_duckduckgo_fallback(self, query: str, max_results: int) -> List[Dict]:
        """DuckDuckGo备用搜索方案"""
        try:
            # 使用DuckDuckGo的即时答案API
            url = "https://api.duckduckgo.com/"
            params = {
                "q": query,
                "format": "json",
                "no_html": "1",
                "skip_disambig": "1"
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            results = []
            
            # 提取即时答案
            if data.get("AbstractText"):
                results.append({
                    "title": data.get("Heading", query),
                    "snippet": data.get("AbstractText", ""),
                    "url": data.get("AbstractURL", "")
                })
            
            # 提取相关主题
            for topic in data.get("RelatedTopics", [])[:max_results-1]:
                if isinstance(topic, dict) and topic.get("Text"):
                    results.append({
                        "title": topic.get("Text", "").split(" - ")[0],
                        "snippet": topic.get("Text", ""),
                        "url": topic.get("FirstURL", "")
                    })
            
            return results[:max_results]
            
        except Exception as e:
            print(f"DuckDuckGo备用搜索失败: {str(e)}")
            return []
    
    def get_api_status(self) -> Dict[str, Any]:
        """获取API状态信息"""
        return {
            "available_apis": self.available_apis,
            "current_config": {
                "google_configured": bool(self.config.get("google_api_key")),
                "bing_configured": bool(self.config.get("bing_api_key")),
                "serpapi_configured": bool(self.config.get("serpapi_key")),
                "duckduckgo_available": True
            },
            "usage_count": self.usage_count,
            "recommended_api": self._select_best_api()
        }


def create_real_search_tool(config: Dict[str, str] = None) -> RealSearchTool:
    """创建真实搜索工具实例"""
    # 从环境变量或配置文件获取API密钥
    import os
    
    search_config = config or {}
    
    # 尝试从环境变量获取配置
    search_config.update({
        "google_api_key": os.getenv("GOOGLE_API_KEY", search_config.get("google_api_key", "")),
        "google_search_engine_id": os.getenv("GOOGLE_SEARCH_ENGINE_ID", search_config.get("google_search_engine_id", "")),
        "bing_api_key": os.getenv("BING_API_KEY", search_config.get("bing_api_key", "")),
        "bing_endpoint": os.getenv("BING_ENDPOINT", search_config.get("bing_endpoint", "https://api.bing.microsoft.com/v7.0/search")),
        "serpapi_key": os.getenv("SERPAPI_KEY", search_config.get("serpapi_key", ""))
    })
    
    return RealSearchTool(search_config)


# 测试函数
def test_search_apis():
    """测试各个搜索API"""
    print("测试真实搜索API功能")
    print("=" * 40)
    
    search_tool = create_real_search_tool()
    status = search_tool.get_api_status()
    
    print("API配置状态:")
    for api, configured in status["current_config"].items():
        print(f"  {api}: {'已配置' if configured else '未配置'}")
    
    print(f"\n可用API: {status['available_apis']}")
    print(f"推荐API: {status['recommended_api']}")
    
    # 测试搜索
    test_query = "Python编程语言"
    print(f"\n测试搜索: {test_query}")
    
    result = search_tool.execute(query=test_query, max_results=3)
    
    if result.success:
        print("搜索成功!")
        print(f"结果长度: {len(result.result)}字符")
        print("结果预览:")
        print(result.result[:300] + "..." if len(result.result) > 300 else result.result)
    else:
        print(f"搜索失败: {result.error_message}")


if __name__ == "__main__":
    test_search_apis()
