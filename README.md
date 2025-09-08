# B1 Agent执行引擎

一个简洁但功能完整的Agent执行引擎，专注于ReAct模式的核心实现和深度执行观测。

## 特性

### 核心功能
- **ReAct模式实现**: 完整的Reasoning + Acting循环
- **工具调用系统**: 支持搜索、计算、文件操作等基础工具
- **智能决策**: 基于上下文的工具选择和任务规划

### 深度观测
- **轨迹捕获**: 记录每一步的输入、输出、耗时、状态变化
- **决策分析**: 分析Agent如何选择工具、制定计划、调整策略
- **性能画像**: Token消耗、API调用次数、执行效率等指标
- **错误诊断**: 异常情况的完整上下文和恢复路径

### 可视化分析
- **执行轨迹可视化**: 直观展示完整的执行过程
- **交互式调试界面**: 实时监控和分析
- **多维度数据统计**: 性能指标和趋势分析
- **轨迹搜索对比**: 快速定位和分析问题

## 系统架构

```
B1_Agent_Execution_Engine/
├── core/                    # 核心引擎模块
│   ├── agent.py            # Agent主控制器
│   ├── react_engine.py     # ReAct模式实现
│   ├── tool_manager.py     # 工具管理器
│   ├── memory.py           # 记忆和状态管理
│   └── models.py           # 数据模型定义
├── tools/                   # 工具集合
│   ├── base_tool.py        # 工具基类
│   ├── search_tool.py      # 搜索工具
│   ├── calculator.py       # 计算工具
│   └── file_tool.py        # 文件操作工具
├── observation/             # 观测系统
│   ├── tracer.py           # 轨迹追踪器
│   ├── analyzer.py         # 决策分析器
│   ├── metrics.py          # 性能指标收集
│   └── storage.py          # 数据存储
├── visualization/           # 可视化系统
│   ├── web_interface.py    # Web界面
│   └── templates/          # HTML模板
├── config/                  # 配置管理
├── examples/               # 示例和测试
└── main.py                 # 主启动文件
```

## 快速开始

### 一键启动（推荐）

```bash
# MacOS/Linux用户
./start.sh

# Windows用户
start.bat
```

一键启动脚本会自动：
- 检查Python环境
- 安装必要依赖  
- 运行系统测试
- 启动Web界面

### 手动启动

```bash
# 1. 安装依赖
pip3 install -r requirements.txt

# 2. 运行系统测试
python3 test_system.py

# 3. 启动Web服务
python3 main.py

# 4. 访问 http://localhost:8000
```

## 使用指南

### Qwen-Plus模型集成

本系统已集成阿里云百炼平台的**Qwen-Plus模型**：

- **模型**: qwen-plus  
- **API密钥**: sk-cc5fd05959ce4dacaba4014612582dab
- **特性**: 中文优化、强推理能力、工具调用支持

### 基础使用

```python
from core.agent import Agent
from core.qwen_client import create_qwen_client

# 使用Qwen-Plus模型
qwen_client = create_qwen_client("sk-cc5fd05959ce4dacaba4014612582dab")
agent = Agent(qwen_client, max_steps=10)

# 执行任务
trace = agent.execute_task("计算 15 + 27 的结果，然后搜索相关的数学知识")

# 查看结果
print(f"执行结果: {trace.final_result}")
print(f"执行步数: {len(trace.steps)}")
print(f"执行时间: {trace.total_duration:.2f}秒")
```

### 观测分析

```python
from observation.tracer import ExecutionTracer
from observation.analyzer import DecisionAnalyzer

# 创建观测组件
tracer = ExecutionTracer()
analyzer = DecisionAnalyzer()

# 开始轨迹追踪
trace_id = tracer.start_trace("我的任务")

# ... 执行任务 ...

# 完成追踪
completed_trace = tracer.end_trace("任务完成", success=True)

# 分析轨迹
analysis = analyzer.analyze_trace(completed_trace)
print("推理质量:", analysis['reasoning_quality'])
print("工具选择:", analysis['tool_selection'])
```

### 自定义工具

```python
from tools.base_tool import BaseTool, ToolResult

class CustomTool(BaseTool):
    def __init__(self):
        super().__init__("custom_tool", "自定义工具描述")
    
    def get_parameters(self):
        return {
            "input": {"type": "string", "required": True, "description": "输入参数"}
        }
    
    def execute(self, **kwargs):
        # 实现工具逻辑
        result = f"处理结果: {kwargs.get('input', '')}"
        return ToolResult(success=True, result=result)

# 注册工具
agent.add_custom_tool(CustomTool())
```

## 配置选项

### 环境变量

| 变量名 | 描述 | 默认值 |
|--------|------|--------|
| `OPENAI_API_KEY` | OpenAI API密钥 | - |
| `OPENAI_MODEL` | 使用的模型 | `gpt-3.5-turbo` |
| `DEBUG` | 调试模式 | `True` |
| `LOG_LEVEL` | 日志级别 | `INFO` |
| `HOST` | Web服务主机 | `127.0.0.1` |
| `PORT` | Web服务端口 | `8000` |
| `DATA_DIR` | 数据存储目录 | `./data` |
| `LOGS_DIR` | 日志存储目录 | `./logs` |

### Agent配置

```python
# 创建Agent时的配置选项
agent = Agent(
    llm_client=openai,
    max_steps=10,        # 最大执行步数
)

# 工具安全配置
file_tool = FileTool(
    allowed_dirs=["./data", "./examples"]  # 允许访问的目录
)
```

## Web界面功能

### 主仪表板
- 系统状态概览
- 执行统计信息
- 最近执行记录
- 实时性能指标

### 任务执行
- 交互式任务提交
- 实时执行状态
- 结果展示和分析

### 轨迹管理
- 执行轨迹列表
- 详细轨迹查看
- 搜索和过滤
- 轨迹对比分析

### 数据分析
- 性能趋势分析
- 工具使用统计
- 错误模式识别
- 效率优化建议

## 开发和测试

### 运行测试

```bash
# 运行基础功能测试
python examples/basic_usage.py

# 测试特定组件
python -c "from core.tool_manager import ToolManager; tm = ToolManager(); print(tm.get_available_tools())"
```

### 添加新工具

1. 继承 `BaseTool` 类
2. 实现 `execute()` 和 `get_parameters()` 方法
3. 在 `ToolManager` 中注册工具

### 扩展观测功能

1. 在 `DecisionAnalyzer` 中添加新的分析方法
2. 在 `MetricsCollector` 中添加新的指标收集
3. 在Web界面中添加相应的可视化

## 设计理念

### 最小化但完整
- 控制代码复杂度（核心功能200-500行）
- 保持功能完整性
- 专注核心价值

### 观测优先
- 将可观测性作为一等公民
- 深度分析每个决策过程
- 提供丰富的调试信息

### 理解导向
- 从零实现核心逻辑
- 避免黑盒框架依赖
- 体现对Agent机制的深度理解

## 性能特点

### 执行效率
- 平均执行时间: < 30秒/任务
- 支持并发执行
- 智能缓存机制

### 资源使用
- 内存占用: < 100MB
- 磁盘存储: 轻量级SQLite
- CPU使用: 低开销设计

### 扩展性
- 模块化架构
- 插件式工具系统
- 灵活的配置管理

## 贡献指南

1. Fork项目
2. 创建功能分支
3. 提交代码变更
4. 发起Pull Request

## 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

## 致谢

感谢所有为这个项目做出贡献的开发者和用户！

---

## 相关链接

- [技术文档](docs/)
- [API参考](docs/api.md)
- [常见问题](docs/faq.md)
- [更新日志](CHANGELOG.md)

**让我们一起探索Agent的奥秘！**
