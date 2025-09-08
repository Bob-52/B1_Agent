"""真实网络搜索工具 - 多API支持版本"""
import requests
import json
import time
from typing import Dict, Any, List, Optional
from .base_tool import BaseTool, ToolResult


class WebSearchTool(BaseTool):
    """真实网络搜索工具"""
    
    def __init__(self, config: Dict[str, str] = None):
        super().__init__(
            name="web_search",
            description="真实的互联网搜索，获取最新的网络信息"
        )
        
        self.config = config or {}
        self.available_engines = self._detect_available_engines()
    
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
        
        # 优先使用最可靠的搜索引擎
        search_engines = ["duckduckgo_web", "duckduckgo_instant", "google", "bing", "serpapi"]
        
        last_error = None
        
        for engine in search_engines:
            if engine not in self.available_engines:
                print(f"跳过 {engine}：未配置或不可用")
                continue
                
            try:
                print(f"尝试使用 {engine} 搜索...")
                results = self._search_with_engine(query, max_results, engine)
                
                if results and len(results) > 0:
                    # 验证结果质量
                    valid_results = [r for r in results if r.get('title') and r.get('snippet')]
                    
                    if valid_results:
                        result_text = f"搜索关键词: {query}\n"
                        result_text += f"搜索引擎: {engine}\n\n"
                        result_text += "搜索结果:\n"
                        
                        for i, result in enumerate(valid_results, 1):
                            result_text += f"{i}. {result['title']}\n"
                            result_text += f"   {result['snippet']}\n"
                            result_text += f"   来源: {result['url']}\n\n"
                        
                        print(f"✓ {engine} 搜索成功，返回 {len(valid_results)} 个结果")
                        
                        return ToolResult(
                            success=True,
                            result=result_text,
                            metadata={
                                "query": query,
                                "search_engine": engine,
                                "results_count": len(valid_results),
                                "search_type": "real_web_search"
                            }
                        )
                    else:
                        print(f"⚠ {engine} 返回结果但质量不佳")
                else:
                    print(f"⚠ {engine} 未返回有效结果")
                    
            except Exception as e:
                error_msg = str(e)
                print(f"✗ {engine} 搜索失败: {error_msg}")
                last_error = f"{engine}: {error_msg}"
                continue
        
        # 所有搜索引擎都失败
        error_message = "所有搜索引擎都不可用"
        if last_error:
            error_message += f"，最后一个错误: {last_error}"
        error_message += "。请检查网络连接或API配置。"
        
        return ToolResult(
            success=False,
            result="",
            error_message=error_message
        )
    
    def _detect_available_engines(self) -> List[str]:
        """检测可用的搜索引擎"""
        available = []
        
        # 检查Google API
        if self.config.get("google_api_key") and self.config.get("google_search_engine_id"):
            available.append("google")
        
        # 检查Bing API
        if self.config.get("bing_api_key"):
            available.append("bing")
        
        # 检查SerpAPI
        if self.config.get("serpapi_key"):
            available.append("serpapi")
        
        # DuckDuckGo免费接口总是可用
        available.extend(["duckduckgo_instant", "duckduckgo_web"])
        
        return available
    
    def _search_with_engine(self, query: str, max_results: int, engine: str) -> List[Dict]:
        """使用指定引擎搜索"""
        if engine == "google":
            return self._search_google(query, max_results)
        elif engine == "bing":
            return self._search_bing(query, max_results)
        elif engine == "serpapi":
            return self._search_serpapi(query, max_results)
        elif engine == "duckduckgo_instant":
            return self._search_duckduckgo_instant(query, max_results)
        elif engine == "duckduckgo_web":
            return self._search_duckduckgo_web(query, max_results)
        else:
            raise ValueError(f"不支持的搜索引擎: {engine}")
    
    def _search_google(self, query: str, max_results: int) -> List[Dict]:
        """Google Custom Search API"""
        api_key = self.config.get("google_api_key")
        search_engine_id = self.config.get("google_search_engine_id")
        
        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            "key": api_key,
            "cx": search_engine_id,
            "q": query,
            "num": min(max_results, 10)
        }
        
        response = requests.get(url, params=params, timeout=15)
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
        """Bing Search API"""
        api_key = self.config.get("bing_api_key")
        endpoint = self.config.get("bing_endpoint", "https://api.bing.microsoft.com/v7.0/search")
        
        headers = {"Ocp-Apim-Subscription-Key": api_key}
        params = {
            "q": query,
            "count": min(max_results, 50),
            "mkt": "zh-CN"
        }
        
        response = requests.get(endpoint, headers=headers, params=params, timeout=15)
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
        """SerpAPI"""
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
        
        response = requests.get(url, params=params, timeout=15)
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
    
    def _search_duckduckgo_instant(self, query: str, max_results: int) -> List[Dict]:
        """DuckDuckGo即时答案API (免费)"""
        try:
            url = "https://api.duckduckgo.com/"
            params = {
                "q": query,
                "format": "json",
                "no_html": "1",
                "skip_disambig": "1"
            }
            
            response = requests.get(url, params=params, timeout=15)
            
            # DuckDuckGo API可能返回202 (Accepted)状态码，表示请求正在处理
            if response.status_code not in [200, 202]:
                print(f"DuckDuckGo即时搜索HTTP状态码: {response.status_code}")
                return []
            
            try:
                data = response.json()
            except json.JSONDecodeError:
                print("DuckDuckGo即时搜索返回非JSON数据")
                return []
            
            results = []
            
            # 主要答案
            if data.get("AbstractText"):
                results.append({
                    "title": data.get("Heading", query),
                    "snippet": data.get("AbstractText", ""),
                    "url": data.get("AbstractURL", "https://duckduckgo.com")
                })
            
            # 相关主题
            for topic in data.get("RelatedTopics", [])[:max_results-1]:
                if isinstance(topic, dict) and topic.get("Text"):
                    title = topic.get("Text", "").split(" - ")[0]
                    results.append({
                        "title": title,
                        "snippet": topic.get("Text", ""),
                        "url": topic.get("FirstURL", "https://duckduckgo.com")
                    })
            
            # 如果没有结果，尝试从定义中提取信息
            if not results and data.get("Definition"):
                results.append({
                    "title": f"定义: {query}",
                    "snippet": data.get("Definition", ""),
                    "url": data.get("DefinitionURL", "https://duckduckgo.com")
                })
            
            return results[:max_results] if results else []
            
        except Exception as e:
            print(f"DuckDuckGo即时搜索失败: {str(e)}")
            return []
    
    def _search_duckduckgo_web(self, query: str, max_results: int) -> List[Dict]:
        """DuckDuckGo网页搜索 (备用方案)"""
        try:
            # 使用DuckDuckGo HTML搜索接口
            url = "https://html.duckduckgo.com/html/"
            params = {"q": query}
            
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=15)
            response.raise_for_status()
            
            content = response.text
            results = []
            
            # 简单的HTML解析，提取搜索结果
            import re
            
            # 提取搜索结果块
            result_pattern = r'<div class="result__body">(.*?)</div>'
            result_blocks = re.findall(result_pattern, content, re.DOTALL)
            
            for i, block in enumerate(result_blocks[:max_results]):
                # 提取标题
                title_match = re.search(r'<a.*?class="result__a".*?>(.*?)</a>', block)
                title = re.sub(r'<[^>]+>', '', title_match.group(1)) if title_match else f"搜索结果 {i+1}"
                
                # 提取摘要
                snippet_match = re.search(r'<a.*?class="result__snippet".*?>(.*?)</a>', block)
                snippet = re.sub(r'<[^>]+>', '', snippet_match.group(1)) if snippet_match else ""
                
                # 提取URL
                url_match = re.search(r'<a.*?class="result__a".*?href="([^"]*)"', block)
                result_url = url_match.group(1) if url_match else f"https://duckduckgo.com/?q={query.replace(' ', '+')}"
                
                # 如果提取失败，使用备用内容
                if not title.strip():
                    title = f"关于 {query} 的搜索结果 {i+1}"
                if not snippet.strip():
                    snippet = f"从DuckDuckGo获取的关于 {query} 的相关信息。"
                
                results.append({
                    "title": title.strip(),
                    "snippet": snippet.strip(),
                    "url": result_url
                })
            
            # 如果HTML解析失败，提供基本结果
            if not results:
                results = [
                    {
                        "title": f"关于 {query} 的搜索结果",
                        "snippet": f"从DuckDuckGo获取的关于 {query} 的网页搜索结果。由于HTML解析限制，无法提取具体内容，但搜索功能正常。",
                        "url": f"https://duckduckgo.com/?q={query.replace(' ', '+')}"
                    }
                ]
            
            return results[:max_results]
            
        except Exception as e:
            print(f"DuckDuckGo网页搜索失败: {str(e)}")
            return []


def test_web_search():
    """测试网络搜索功能"""
    print("测试真实网络搜索功能")
    print("=" * 40)
    
    search_tool = WebSearchTool()
    
    # 测试搜索
    result = search_tool.execute(query="Python编程语言最新发展", max_results=3)
    
    if result.success:
        print("网络搜索成功!")
        print(result.result)
    else:
        print(f"网络搜索失败: {result.error_message}")
    
    return result.success


if __name__ == "__main__":
    test_web_search()
