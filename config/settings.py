"""应用配置设置"""
import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置类"""
    
    # Qwen-Plus模型配置
    qwen_api_key: str = "sk-cc5fd05959ce4dacaba4014612582dab"
    qwen_model: str = "qwen-plus"
    
    # 搜索API配置
    use_real_search: bool = True  # 是否使用真实搜索
    google_api_key: str = ""
    google_search_engine_id: str = ""
    bing_api_key: str = ""
    bing_endpoint: str = "https://api.bing.microsoft.com/v7.0/search"
    serpapi_key: str = ""
    
    # 应用配置
    debug: bool = True
    log_level: str = "INFO"
    
    # Web服务配置
    host: str = "127.0.0.1"
    port: int = 8000
    
    # 数据存储配置
    data_dir: str = "./data"
    logs_dir: str = "./logs"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# 全局设置实例
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """获取应用配置实例"""
    global _settings
    if _settings is None:
        _settings = Settings()
        
        # 确保数据目录存在
        os.makedirs(_settings.data_dir, exist_ok=True)
        os.makedirs(_settings.logs_dir, exist_ok=True)
        
    return _settings
