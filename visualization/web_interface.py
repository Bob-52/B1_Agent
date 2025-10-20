"""Web界面主入口"""
import json
import openai
from datetime import datetime
from fastapi import FastAPI, Request, HTTPException, Form
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
from typing import Dict, Any, Optional

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.agent import Agent
from core.streaming_agent import StreamingAgent
from observation.tracer import ExecutionTracer
from observation.analyzer import DecisionAnalyzer
from observation.metrics import MetricsCollector
from observation.storage import TraceStorage
from observation.data_analyzer import DataAnalyzer
from config import get_settings


class WebInterface:
    """Web界面管理器"""
    
    def __init__(self):
        self.settings = get_settings()
        self.app = FastAPI(title="B1 Agent Execution Engine", version="1.0.0")
        
        # 初始化组件
        self.tracer = ExecutionTracer()
        self.analyzer = DecisionAnalyzer()
        self.metrics_collector = MetricsCollector()
        self.storage = TraceStorage()
        self.data_analyzer = DataAnalyzer()
        
        # 初始化Qwen-Plus Agent
        self.agent = None
        self.llm_client = None
        
        if self.settings.qwen_api_key:
            from core.qwen_client import create_qwen_client
            try:
                self.llm_client = create_qwen_client(self.settings.qwen_api_key)
                self.agent = Agent(self.llm_client, max_steps=10, use_real_search=self.settings.use_real_search)
                self.streaming_agent = StreamingAgent(self.llm_client, max_steps=10)
                print("使用Qwen-Plus模型")
                if self.settings.use_real_search:
                    print("已启用真实网络搜索")
                else:
                    print("使用模拟搜索（演示模式）")
            except Exception as e:
                print(f"Qwen-Plus初始化失败: {str(e)}")
        else:
            print("警告: 未设置Qwen API密钥")
        
        # 设置模板和静态文件
        self.templates_dir = Path(__file__).parent / "templates"
        self.static_dir = Path(__file__).parent / "static"
        
        # 创建目录
        self.templates_dir.mkdir(exist_ok=True)
        self.static_dir.mkdir(exist_ok=True)
        
        # 配置模板
        self.templates = Jinja2Templates(directory=str(self.templates_dir))
        
        # 挂载静态文件
        self.app.mount("/static", StaticFiles(directory=str(self.static_dir)), name="static")
        
        # 注册路由
        self._register_routes()
        
        # 创建模板文件
        self._create_templates()
        self._create_static_files()
    
    def _register_routes(self) -> None:
        """注册所有路由"""
        
        @self.app.get("/", response_class=HTMLResponse)
        async def dashboard(request: Request):
            """主仪表板"""
            # 获取基本统计信息
            stats = self.storage.get_statistics()
            recent_traces = self.storage.get_all_traces(limit=5)
            system_metrics = self.metrics_collector.get_real_time_metrics()
            
            return self.templates.TemplateResponse("dashboard.html", {
                "request": request,
                "stats": stats,
                "recent_traces": recent_traces,
                "system_metrics": system_metrics,
                "agent_available": self.agent is not None
            })
        
        @self.app.get("/execute", response_class=HTMLResponse)
        async def execute_page(request: Request):
            """任务执行页面"""
            return self.templates.TemplateResponse("execute.html", {
                "request": request,
                "agent_available": self.agent is not None
            })
        
        @self.app.post("/api/execute")
        async def execute_task(task: str = Form(...)):
            """执行任务API"""
            if not self.agent:
                raise HTTPException(status_code=400, detail="Agent未配置，请设置Qwen API密钥")
            
            try:
                # 执行任务（Agent内部已有完整的追踪）
                trace = self.agent.execute_task(task)
                
                # 保存到存储
                self.storage.save_trace(trace)
                
                # 收集指标
                metrics = self.metrics_collector.collect_trace_metrics(trace)
                
                return {
                    "success": True,
                    "trace_id": trace.trace_id,
                    "result": trace.final_result,
                    "steps": len(trace.steps),
                    "duration": trace.total_duration,
                    "metrics": metrics
                }
                
            except Exception as e:
                return {"success": False, "error": str(e)}
        
        @self.app.get("/traces", response_class=HTMLResponse)
        async def traces_page(request: Request):
            """轨迹列表页面"""
            traces = self.storage.get_all_traces(limit=20)
            return self.templates.TemplateResponse("traces.html", {
                "request": request,
                "traces": traces
            })
        
        @self.app.get("/trace/{trace_id}", response_class=HTMLResponse)
        async def trace_detail(request: Request, trace_id: str):
            """轨迹详情页面"""
            trace = self.storage.load_trace(trace_id)
            if not trace:
                raise HTTPException(status_code=404, detail="轨迹不存在")
            
            # 分析轨迹
            analysis = self.analyzer.analyze_trace(trace)
            
            return self.templates.TemplateResponse("trace_detail.html", {
                "request": request,
                "trace": trace,
                "analysis": analysis
            })
        
        @self.app.get("/analytics", response_class=HTMLResponse)
        async def analytics_redirect(request: Request):
            """兼容旧链接，重定向到数据分析面板"""
            from fastapi.responses import RedirectResponse
            return RedirectResponse(url="/data-analysis", status_code=307)
        
        @self.app.get("/data-analysis", response_class=HTMLResponse)
        async def data_analysis_page(request: Request):
            """数据分析面板页面"""
            return self.templates.TemplateResponse("data_analysis.html", {
                "request": request
            })
        
        @self.app.get("/api/traces")
        async def api_get_traces(limit: int = 20, offset: int = 0):
            """获取轨迹列表API"""
            traces = self.storage.get_all_traces(limit=limit, offset=offset)
            return {"traces": traces}
        
        @self.app.get("/api/trace/{trace_id}")
        async def api_get_trace(trace_id: str):
            """获取轨迹详情API"""
            trace = self.storage.load_trace(trace_id)
            if not trace:
                raise HTTPException(status_code=404, detail="轨迹不存在")
            
            return {
                "trace": self.storage._trace_to_dict(trace),
                "analysis": self.analyzer.analyze_trace(trace)
            }
        
        @self.app.get("/api/metrics/realtime")
        async def api_realtime_metrics():
            """实时指标API"""
            return self.metrics_collector.get_real_time_metrics()
        
        @self.app.get("/api/stats")
        async def api_get_stats():
            """统计信息API"""
            return self.storage.get_statistics()
        
        @self.app.post("/api/search")
        async def api_search_traces(query: str = Form(...)):
            """搜索轨迹API"""
            traces = self.storage.search_traces(query)
            return {"traces": traces}
        
        @self.app.get("/api/data-analysis/comprehensive")
        async def api_comprehensive_analysis(days: int = 30):
            """获取综合数据分析报告API"""
            try:
                analysis = self.data_analyzer.get_comprehensive_analysis(days)
                return analysis
            except Exception as e:
                return {"error": str(e), "status": "error"}
        
        @self.app.get("/api/data-analysis/thought-quality")
        async def api_thought_quality_analysis(days: int = 30):
            """获取思维质量分析API"""
            try:
                traces = self.data_analyzer._get_recent_traces(days)
                analysis = self.data_analyzer._analyze_thought_quality_trends(traces)
                return analysis
            except Exception as e:
                return {"error": str(e), "status": "error"}
        
        @self.app.get("/api/data-analysis/completion-quality")
        async def api_completion_quality_analysis(days: int = 30):
            """获取完成质量分析API"""
            try:
                traces = self.data_analyzer._get_recent_traces(days)
                analysis = self.data_analyzer._analyze_completion_quality(traces)
                return analysis
            except Exception as e:
                return {"error": str(e), "status": "error"}
        
        @self.app.get("/api/data-analysis/token-efficiency")
        async def api_token_efficiency_analysis(days: int = 30):
            """获取Token效率分析API"""
            try:
                traces = self.data_analyzer._get_recent_traces(days)
                analysis = self.data_analyzer._analyze_token_efficiency(traces)
                return analysis
            except Exception as e:
                return {"error": str(e), "status": "error"}
        
        @self.app.get("/api/data-analysis/token-costs")
        async def api_token_costs_analysis(days: int = 30):
            """获取Token成本分析API"""
            try:
                traces = self.data_analyzer._get_recent_traces(days)
                analysis = self.data_analyzer._analyze_token_costs(traces)
                return analysis
            except Exception as e:
                return {"error": str(e), "status": "error"}
        
        @self.app.get("/api/execution/status")
        async def api_execution_status():
            """获取执行状态API（为流式输出准备）"""
            # 这里可以返回当前执行状态
            # 在真实实现中，可以连接到Agent的实时执行状态
            return {
                "status": "running",
                "current_step": 1,
                "total_steps": 3,
                "current_action": "搜索相关信息",
                "message": "正在执行ReAct推理过程..."
            }
        
        @self.app.post("/api/execute/stream")
        async def api_execute_streaming(task: str = Form(...)):
            """流式执行任务API"""
            if not self.streaming_agent:
                raise HTTPException(status_code=400, detail="StreamingAgent未配置")
            
            async def generate_stream():
                try:
                    async for event in self.streaming_agent.execute_task_streaming(task):
                        # 发送Server-Sent Events格式的数据
                        yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                except Exception as e:
                    error_event = {
                        "type": "error",
                        "error": str(e),
                        "timestamp": datetime.now().isoformat()
                    }
                    yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n"
            
            return StreamingResponse(
                generate_stream(),
                media_type="text/plain",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "Content-Type": "text/event-stream"
                }
            )
    
    def _create_templates(self) -> None:
        """创建HTML模板"""
        
        # 基础模板
        base_template = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}B1 Agent 执行引擎{% endblock %}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <link href="/static/style.css" rel="stylesheet">
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container">
            <a class="navbar-brand" href="/">
                <i class="fas fa-robot"></i> B1 Agent 引擎
            </a>
            <div class="navbar-nav">
                <a class="nav-link" href="/"><i class="fas fa-tachometer-alt"></i> 仪表板</a>
                <a class="nav-link" href="/execute"><i class="fas fa-play"></i> 执行任务</a>
                <a class="nav-link" href="/traces"><i class="fas fa-list"></i> 轨迹记录</a>
                <a class="nav-link" href="/data-analysis"><i class="fas fa-chart-line"></i> 数据分析</a>
            </div>
        </div>
    </nav>
    
    <div class="container mt-4">
        {% block content %}{% endblock %}
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script src="/static/app.js"></script>
    {% block scripts %}{% endblock %}
</body>
</html>'''
        
        # 仪表板模板
        dashboard_template = '''{% extends "base.html" %}

{% block title %}仪表板 - B1 Agent 执行引擎{% endblock %}

{% block content %}
<div class="row">
    <div class="col-12">
        <h1><i class="fas fa-tachometer-alt"></i> 系统仪表板</h1>
    </div>
</div>

<div class="row mt-4">
    <div class="col-md-3">
        <div class="card bg-primary text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between">
                    <div>
                        <h4>{{ stats.total_traces or 0 }}</h4>
                        <p>总执行次数</p>
                    </div>
                    <div class="align-self-center">
                        <i class="fas fa-play fa-2x"></i>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <div class="col-md-3">
        <div class="card bg-success text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between">
                    <div>
                        <h4>{{ "%.1f"|format((stats.success_rate or 0) * 100) }}%</h4>
                        <p>成功率</p>
                    </div>
                    <div class="align-self-center">
                        <i class="fas fa-check fa-2x"></i>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <div class="col-md-3">
        <div class="card bg-info text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between">
                    <div>
                        <h4>{{ stats.total_steps or 0 }}</h4>
                        <p>总执行步数</p>
                    </div>
                    <div class="align-self-center">
                        <i class="fas fa-list fa-2x"></i>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <div class="col-md-3">
        <div class="card bg-warning text-white">
            <div class="card-body">
                <div class="d-flex justify-content-between">
                    <div>
                        <h4>{{ stats.recent_activity or 0 }}</h4>
                        <p>24小时内活动</p>
                    </div>
                    <div class="align-self-center">
                        <i class="fas fa-clock fa-2x"></i>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>

<div class="row mt-4">
    <div class="col-md-8">
        <div class="card">
            <div class="card-header">
                <h5><i class="fas fa-list"></i> 最近执行记录</h5>
            </div>
            <div class="card-body">
                {% if recent_traces %}
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>任务</th>
                                <th>状态</th>
                                <th>步数</th>
                                <th>执行时间</th>
                                <th>开始时间</th>
                                <th>操作</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for trace in recent_traces %}
                            <tr>
                                <td>{{ trace.task[:50] }}...</td>
                                <td>
                                    {% if trace.success %}
                                    <span class="badge bg-success">成功</span>
                                    {% else %}
                                    <span class="badge bg-danger">失败</span>
                                    {% endif %}
                                </td>
                                <td>{{ trace.total_steps }}</td>
                                <td>{{ "%.2f"|format(trace.total_duration or 0) }}s</td>
                                <td>{{ trace.start_time[:19] }}</td>
                                <td>
                                    <a href="/trace/{{ trace.trace_id }}" class="btn btn-sm btn-outline-primary">
                                        <i class="fas fa-eye"></i> 查看
                                    </a>
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
                {% else %}
                <p class="text-muted">暂无执行记录</p>
                {% endif %}
            </div>
        </div>
    </div>
    
    <div class="col-md-4">
        <div class="card">
            <div class="card-header">
                <h5><i class="fas fa-server"></i> 系统状态</h5>
            </div>
            <div class="card-body">
                <p><strong>Agent状态:</strong> 
                    {% if agent_available %}
                    <span class="badge bg-success">可用</span>
                    {% else %}
                    <span class="badge bg-warning">未配置</span>
                    {% endif %}
                </p>
                <p><strong>数据库大小:</strong> {{ stats.database_size.total_mb or 0 }} MB</p>
                <hr>
                <a href="/execute" class="btn btn-primary w-100">
                    <i class="fas fa-play"></i> 执行新任务
                </a>
            </div>
        </div>
    </div>
</div>
{% endblock %}'''
        
        # 任务执行模板
        execute_template = '''{% extends "base.html" %}

{% block title %}执行任务 - B1 Agent 执行引擎{% endblock %}

{% block content %}
<div class="row">
    <div class="col-12">
        <h1><i class="fas fa-play"></i> 执行任务</h1>
    </div>
</div>

<div class="row mt-4">
    <div class="col-md-8">
        <div class="card">
            <div class="card-header">
                <h5>新任务执行</h5>
            </div>
            <div class="card-body">
                {% if not agent_available %}
                <div class="alert alert-warning">
                    <i class="fas fa-exclamation-triangle"></i>
                    Agent未配置，请在配置文件中设置Qwen API密钥
                </div>
                {% endif %}
                
                <form id="executeForm" {% if not agent_available %}style="display:none"{% endif %}>
                    <div class="mb-3">
                        <label for="task" class="form-label">任务描述</label>
                        <textarea class="form-control" id="task" name="task" rows="4" 
                                placeholder="请描述您希望Agent执行的任务..." required></textarea>
                    </div>
                    <button type="submit" class="btn btn-primary" id="executeBtn">
                        <i class="fas fa-play"></i> 执行任务
                    </button>
                </form>
                
                <div id="executionResult" class="mt-4" style="display:none">
                    <h6>执行结果</h6>
                    <div id="resultContent"></div>
                </div>
                
                <!-- 流式输出窗口 -->
                <div id="streamingOutput" class="mt-4" style="display:none">
                    <h6><i class="fas fa-stream"></i> 执行过程 (ReAct推理范式)</h6>
                    <div id="streamingContent" class="bg-light border rounded p-3" style="height: 400px; overflow-y: auto; font-family: 'Courier New', monospace;">
                        <div id="streamingSteps"></div>
                    </div>
                    <div class="mt-2">
                        <small class="text-muted">
                            <i class="fas fa-info-circle"></i> 
                            实时显示Agent的思考(Reasoning)、行动(Acting)、观察(Observing)过程
                        </small>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <div class="col-md-4">
        <div class="card">
            <div class="card-header">
                <h5>执行状态</h5>
            </div>
            <div class="card-body" id="executionStatus">
                <p class="text-muted">等待任务执行...</p>
            </div>
        </div>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
document.getElementById('executeForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const executeBtn = document.getElementById('executeBtn');
    const statusDiv = document.getElementById('executionStatus');
    const resultDiv = document.getElementById('executionResult');
    const streamingDiv = document.getElementById('streamingOutput');
    const streamingSteps = document.getElementById('streamingSteps');
    
    executeBtn.disabled = true;
    executeBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 执行中...';
    
    statusDiv.innerHTML = '<p class="text-info"><i class="fas fa-spinner fa-spin"></i> 正在执行任务...</p>';
    
    // 显示流式输出窗口
    streamingDiv.style.display = 'block';
    streamingSteps.innerHTML = '<div class="text-info"><i class="fas fa-play"></i> 开始执行任务...</div>';
    
    try {
        const formData = new FormData();
        formData.append('task', document.getElementById('task').value);
        
        // 启动流式监控
        const taskText = document.getElementById('task').value;
        startRealStreamingMonitor(taskText);
        
        const response = await fetch('/api/execute', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            statusDiv.innerHTML = '<p class="text-success"><i class="fas fa-check"></i> 执行完成</p>';
            resultDiv.style.display = 'block';
            resultDiv.querySelector('#resultContent').innerHTML = `
                <div class="alert alert-success">
                    <strong>执行成功!</strong><br>
                    <strong>轨迹ID:</strong> ${result.trace_id}<br>
                    <strong>执行步数:</strong> ${result.steps}<br>
                    <strong>执行时间:</strong> ${result.duration.toFixed(2)}秒<br>
                    <strong>结果:</strong> ${result.result}
                </div>
                <a href="/trace/${result.trace_id}" class="btn btn-outline-primary">查看详细轨迹</a>
            `;
        } else {
            statusDiv.innerHTML = '<p class="text-danger"><i class="fas fa-times"></i> 执行失败</p>';
            resultDiv.style.display = 'block';
            resultDiv.querySelector('#resultContent').innerHTML = `
                <div class="alert alert-danger">
                    <strong>执行失败:</strong> ${result.error}
                </div>
            `;
        }
    } catch (error) {
        statusDiv.innerHTML = '<p class="text-danger"><i class="fas fa-times"></i> 执行出错</p>';
        resultDiv.style.display = 'block';
        resultDiv.querySelector('#resultContent').innerHTML = `
            <div class="alert alert-danger">
                <strong>网络错误:</strong> ${error.message}
            </div>
        `;
    }
    
    executeBtn.disabled = false;
    executeBtn.innerHTML = '<i class="fas fa-play"></i> 执行任务';
});

// 流式监控函数
let streamingInterval;
let eventSource;

function startRealStreamingMonitor(taskText) {
    const streamingSteps = document.getElementById('streamingSteps');
    streamingSteps.innerHTML = '';
    
    // 尝试使用真实的流式输出
    try {
        // 启动Server-Sent Events连接
        const formData = new FormData();
        formData.append('task', taskText);
        
        fetch('/api/execute/stream', {
            method: 'POST',
            body: formData
        }).then(response => {
            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            
            function readStream() {
                reader.read().then(({ done, value }) => {
                    if (done) {
                        return;
                    }
                    
                    const chunk = decoder.decode(value);
                    const lines = chunk.split('\n');
                    
                    for (const line of lines) {
                        if (line.startsWith('data: ')) {
                            try {
                                const eventData = JSON.parse(line.substring(6));
                                handleStreamingEvent(eventData, streamingSteps);
                            } catch (e) {
                                console.log('解析流式数据失败:', e);
                            }
                        }
                    }
                    
                    readStream();
                });
            }
            
            readStream();
        }).catch(error => {
            console.log('流式输出不可用，使用模拟显示:', error);
            simulateStreamingOutput(taskText, streamingSteps);
        });
        
    } catch (error) {
        console.log('流式输出初始化失败，使用模拟显示:', error);
        simulateStreamingOutput(taskText, streamingSteps);
    }
}

function handleStreamingEvent(event, container) {
    switch (event.type) {
        case 'start':
            addStreamingStep(container, {
                type: 'start',
                content: `开始执行任务: ${event.task}`,
                time: new Date(event.timestamp).toLocaleTimeString()
            });
            break;
            
        case 'step_start':
            addStreamingStep(container, {
                type: 'step',
                content: `执行步骤 ${event.step_number}`,
                time: new Date(event.timestamp).toLocaleTimeString()
            });
            break;
            
        case 'reasoning':
            addStreamingStep(container, {
                type: 'reasoning',
                content: `思考: ${event.content}`,
                time: new Date(event.timestamp).toLocaleTimeString()
            });
            break;
            
        case 'acting':
            addStreamingStep(container, {
                type: 'acting',
                content: `行动: 使用${event.tool_name}工具`,
                time: new Date(event.timestamp).toLocaleTimeString()
            });
            break;
            
        case 'tool_result':
            const resultText = event.success ? 
                `工具执行成功 (${event.duration.toFixed(2)}s)` : 
                `工具执行失败: ${event.result}`;
            addStreamingStep(container, {
                type: 'tool_result',
                content: resultText,
                time: new Date(event.timestamp).toLocaleTimeString()
            });
            break;
            
        case 'observing':
            addStreamingStep(container, {
                type: 'observing',
                content: `观察: ${event.content.substring(0, 100)}...`,
                time: new Date(event.timestamp).toLocaleTimeString()
            });
            break;
            
        case 'complete':
            addStreamingStep(container, {
                type: 'complete',
                content: `任务完成! 共执行${event.total_steps}步，耗时${event.total_duration.toFixed(2)}秒`,
                time: new Date(event.timestamp).toLocaleTimeString()
            });
            break;
            
        case 'error':
        case 'timeout':
        case 'abort':
            addStreamingStep(container, {
                type: 'error',
                content: `执行${event.type}: ${event.reason || event.error || '超时'}`,
                time: new Date(event.timestamp).toLocaleTimeString()
            });
            break;
    }
}

function startStreamingMonitor(taskText) {
    let stepCount = 0;
    const streamingSteps = document.getElementById('streamingSteps');
    
    // 模拟流式输出（在实际应用中，这里应该连接到WebSocket或SSE）
    streamingInterval = setInterval(async () => {
        try {
            // 获取最新的执行状态
            const response = await fetch('/api/execution/status');
            if (response.ok) {
                const status = await response.json();
                updateStreamingDisplay(status, streamingSteps);
            }
        } catch (error) {
            console.log('流式监控暂时不可用，使用模拟显示');
            // 使用模拟的流式输出
            simulateStreamingOutput(taskText, streamingSteps);
            clearInterval(streamingInterval);
        }
    }, 1000);
}

function simulateStreamingOutput(taskText, container) {
    // 模拟ReAct执行过程的流式输出
    const steps = [
        {
            type: 'reasoning',
            content: `分析任务: ${taskText}`,
            time: new Date().toLocaleTimeString()
        },
        {
            type: 'reasoning', 
            content: '确定执行策略：需要搜索信息并进行计算',
            time: new Date().toLocaleTimeString()
        },
        {
            type: 'acting',
            content: '执行行动：使用search工具搜索相关信息',
            time: new Date().toLocaleTimeString()
        },
        {
            type: 'observing',
            content: '观察结果：获得搜索数据，准备进行计算',
            time: new Date().toLocaleTimeString()
        },
        {
            type: 'acting',
            content: '执行行动：使用calculator工具进行数值计算',
            time: new Date().toLocaleTimeString()
        },
        {
            type: 'observing',
            content: '观察结果：计算完成，准备总结答案',
            time: new Date().toLocaleTimeString()
        },
        {
            type: 'reasoning',
            content: '推理完成：整合信息，生成最终回答',
            time: new Date().toLocaleTimeString()
        }
    ];
    
    let currentStep = 0;
    
    const stepInterval = setInterval(() => {
        if (currentStep < steps.length) {
            const step = steps[currentStep];
            addStreamingStep(container, step);
            currentStep++;
        } else {
            clearInterval(stepInterval);
            addStreamingStep(container, {
                type: 'complete',
                content: '执行完成',
                time: new Date().toLocaleTimeString()
            });
        }
    }, 800);
}

function addStreamingStep(container, step) {
    const stepDiv = document.createElement('div');
    stepDiv.className = 'mb-2 p-2 border-start border-3';
    
    let borderColor = 'border-secondary';
    let icon = 'fas fa-circle';
    let textColor = 'text-secondary';
    
    switch (step.type) {
        case 'reasoning':
            borderColor = 'border-info';
            icon = 'fas fa-brain';
            textColor = 'text-info';
            break;
        case 'acting':
            borderColor = 'border-warning';
            icon = 'fas fa-cogs';
            textColor = 'text-warning';
            break;
        case 'observing':
            borderColor = 'border-success';
            icon = 'fas fa-eye';
            textColor = 'text-success';
            break;
        case 'complete':
            borderColor = 'border-primary';
            icon = 'fas fa-check';
            textColor = 'text-primary';
            break;
    }
    
    stepDiv.className += ` ${borderColor}`;
    stepDiv.innerHTML = `
        <div class="d-flex justify-content-between align-items-start">
            <div class="flex-grow-1">
                <i class="${icon} ${textColor}"></i>
                <strong class="${textColor}">${step.type.charAt(0).toUpperCase() + step.type.slice(1)}:</strong>
                <span class="ms-2">${step.content}</span>
            </div>
            <small class="text-muted">${step.time}</small>
        </div>
    `;
    
    container.appendChild(stepDiv);
    
    // 自动滚动到底部
    const streamingContent = document.getElementById('streamingContent');
    streamingContent.scrollTop = streamingContent.scrollHeight;
}

function updateStreamingDisplay(status, container) {
    // 实际应用中用于更新真实的执行状态
    // 这里可以连接到后端的WebSocket或SSE
}

function stopStreamingMonitor() {
    if (streamingInterval) {
        clearInterval(streamingInterval);
    }
}
</script>
{% endblock %}'''
        
        # 保存模板文件
        templates = {
            "base.html": base_template,
            "dashboard.html": dashboard_template,
            "execute.html": execute_template,
            "traces.html": '''{% extends "base.html" %}

{% block title %}轨迹记录 - B1 Agent 执行引擎{% endblock %}

{% block content %}
<div class="row">
    <div class="col-12">
        <h1><i class="fas fa-list"></i> 执行轨迹记录</h1>
    </div>
</div>

<div class="row mt-4">
    <div class="col-12">
        <div class="card">
            <div class="card-header d-flex justify-content-between align-items-center">
                <h5><i class="fas fa-history"></i> 历史轨迹</h5>
                <div>
                    <button class="btn btn-outline-primary btn-sm" onclick="refreshTraces()">
                        <i class="fas fa-refresh"></i> 刷新
                    </button>
                </div>
            </div>
            <div class="card-body">
                {% if traces %}
                <div class="table-responsive">
                    <table class="table table-striped table-hover">
                        <thead>
                            <tr>
                                <th>轨迹ID</th>
                                <th>任务</th>
                                <th>状态</th>
                                <th>步数</th>
                                <th>执行时间</th>
                                <th>开始时间</th>
                                <th>操作</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for trace in traces %}
                            <tr>
                                <td>
                                    <code class="small">{{ trace.trace_id[:8] }}...</code>
                                </td>
                                <td>
                                    <span title="{{ trace.task }}">
                                        {{ trace.task[:50] }}{% if trace.task|length > 50 %}...{% endif %}
                                    </span>
                                </td>
                                <td>
                                    {% if trace.success %}
                                    <span class="badge bg-success">成功</span>
                                    {% else %}
                                    <span class="badge bg-danger">失败</span>
                                    {% endif %}
                                </td>
                                <td>{{ trace.total_steps or 0 }}</td>
                                <td>{{ "%.2f"|format(trace.total_duration or 0) }}s</td>
                                <td>{{ trace.start_time[:19] if trace.start_time else "未知" }}</td>
                                <td>
                                    <a href="/trace/{{ trace.trace_id }}" class="btn btn-sm btn-outline-primary">
                                        <i class="fas fa-eye"></i> 查看
                                    </a>
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
                {% else %}
                <div class="alert alert-info">
                    <i class="fas fa-info-circle"></i> 暂无执行记录，请先<a href="/execute">执行任务</a>
                </div>
                {% endif %}
            </div>
        </div>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
function refreshTraces() {
    location.reload();
}
</script>
{% endblock %}''',
            "trace_detail.html": '''{% extends "base.html" %}

{% block title %}轨迹详情 - B1 Agent 执行引擎{% endblock %}

{% block content %}
<div class="row">
    <div class="col-12">
        <h1><i class="fas fa-search"></i> 执行轨迹详情</h1>
    </div>
</div>

<div class="row mt-3">
    <div class="col-12">
        <div class="card">
            <div class="card-header">
                <h5><i class="fas fa-info-circle"></i> 基本信息</h5>
            </div>
            <div class="card-body">
                <div class="row">
                    <div class="col-md-6">
                        <p><strong>轨迹ID:</strong> <code>{{ trace.trace_id }}</code></p>
                        <p><strong>任务:</strong> {{ trace.task }}</p>
                        <p><strong>最终结果:</strong> {{ trace.final_result }}</p>
                    </div>
                    <div class="col-md-6">
                        <p><strong>执行时长:</strong> {{ "%.2f"|format(trace.total_duration) }}秒</p>
                        <p><strong>执行步数:</strong> {{ trace.total_steps }}</p>
                        <p><strong>成功状态:</strong> 
                            <span class="badge {% if trace.success %}bg-success{% else %}bg-danger{% endif %}">
                                {{ "成功" if trace.success else "失败" }}
                            </span>
                        </p>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>

<div class="row mt-4">
    <div class="col-12">
        <div class="card">
            <div class="card-header">
                <h5><i class="fas fa-list-ol"></i> 执行步骤详情</h5>
            </div>
            <div class="card-body">
                {% if trace.steps %}
                    {% for step in trace.steps %}
                    <div class="card mb-3">
                        <div class="card-header">
                            <h6>步骤 {{ step.step_number }}
                                {% if step.action %}
                                    - {{ step.action.tool_name }}
                                {% endif %}
                            </h6>
                        </div>
                        <div class="card-body">
                            <div class="mb-3">
                                <strong>思考:</strong>
                                <div class="bg-light p-2 rounded mt-1">{{ step.thought or "无思考记录" }}</div>
                            </div>
                            
                            {% if step.action %}
                            <div class="mb-3">
                                <strong>行动:</strong>
                                <div class="bg-light p-2 rounded mt-1">
                                    工具: {{ step.action.tool_name }}<br>
                                    参数: {{ step.action.parameters | tojson if step.action.parameters else "无参数" }}<br>
                                    结果: {{ step.action.result[:200] if step.action.result else "无结果" }}
                                </div>
                            </div>
                            {% endif %}
                            
                            <div class="mb-3">
                                <strong>观察:</strong>
                                <div class="bg-light p-2 rounded mt-1">{{ step.observation or "无观察记录" }}</div>
                            </div>
                        </div>
                    </div>
                    {% endfor %}
                {% else %}
                    <div class="alert alert-info">
                        <i class="fas fa-info-circle"></i> 该轨迹没有执行步骤记录
                    </div>
                {% endif %}
            </div>
        </div>
    </div>
</div>

<div class="row mt-4">
    <div class="col-12">
        <a href="/traces" class="btn btn-secondary">
            <i class="fas fa-arrow-left"></i> 返回轨迹列表
        </a>
    </div>
</div>
{% endblock %}''',
            "analytics.html": "{% extends 'base.html' %}{% block content %}<h1>数据分析</h1><p>开发中...</p>{% endblock %}"
        }
        
        for filename, content in templates.items():
            template_file = self.templates_dir / filename
            with open(template_file, 'w', encoding='utf-8') as f:
                f.write(content)
    
    def _create_static_files(self) -> None:
        """创建静态文件"""
        
        # CSS样式
        css_content = '''
        .card {
            border: none;
            box-shadow: 0 0.125rem 0.25rem rgba(0, 0, 0, 0.075);
            margin-bottom: 1rem;
        }
        
        .card-header {
            background-color: #f8f9fa;
            border-bottom: 1px solid #dee2e6;
        }
        
        .navbar-brand {
            font-weight: bold;
        }
        
        .badge {
            font-size: 0.75em;
        }
        
        .table th {
            border-top: none;
            font-weight: 600;
        }
        
        .btn {
            border-radius: 0.375rem;
        }
        
        .alert {
            border-radius: 0.5rem;
        }
        
        .text-muted {
            color: #6c757d !important;
        }
        '''
        
        # JavaScript
        js_content = '''
        // 通用工具函数
        function formatDuration(seconds) {
            if (seconds < 60) {
                return seconds.toFixed(2) + 's';
            } else if (seconds < 3600) {
                return Math.floor(seconds / 60) + 'm ' + (seconds % 60).toFixed(0) + 's';
            } else {
                return Math.floor(seconds / 3600) + 'h ' + Math.floor((seconds % 3600) / 60) + 'm';
            }
        }
        
        function formatTimestamp(timestamp) {
            return new Date(timestamp).toLocaleString('zh-CN');
        }
        
        // 实时更新功能
        function updateRealTimeMetrics() {
            fetch('/api/metrics/realtime')
                .then(response => response.json())
                .then(data => {
                    // 更新实时指标显示
                    console.log('实时指标:', data);
                })
                .catch(error => {
                    console.error('获取实时指标失败:', error);
                });
        }
        
        // 页面加载完成后的初始化
        document.addEventListener('DOMContentLoaded', function() {
            // 每30秒更新一次实时指标
            setInterval(updateRealTimeMetrics, 30000);
        });
        '''
        
        # 保存静态文件
        css_file = self.static_dir / "style.css"
        with open(css_file, 'w', encoding='utf-8') as f:
            f.write(css_content)
        
        js_file = self.static_dir / "app.js"
        with open(js_file, 'w', encoding='utf-8') as f:
            f.write(js_content)
    
    def run(self, host: str = None, port: int = None, auto_open: bool = True) -> None:
        """运行Web服务"""
        import uvicorn
        import webbrowser
        import threading
        import time
        
        host = host or self.settings.host
        port = port or self.settings.port
        url = f"http://{host}:{port}"
        
        print(f"启动B1 Agent执行引擎Web界面...")
        print(f"访问地址: {url}")
        
        if not self.settings.qwen_api_key:
            print("警告: 未设置Qwen API密钥，Agent功能将不可用")
            print("   请在配置文件中设置 QWEN_API_KEY")
        
        # 自动打开浏览器
        if auto_open:
            def open_browser():
                time.sleep(2)  # 等待服务器启动
                try:
                    print(f"正在打开浏览器...")
                    webbrowser.open(url)
                    print(f"浏览器已打开: {url}")
                except Exception as e:
                    print(f"无法自动打开浏览器: {str(e)}")
                    print(f"   请手动访问: {url}")
            
            # 在后台线程中打开浏览器
            browser_thread = threading.Thread(target=open_browser, daemon=True)
            browser_thread.start()
        
        uvicorn.run(
            self.app,
            host=host,
            port=port,
            log_level=self.settings.log_level.lower()
        )
