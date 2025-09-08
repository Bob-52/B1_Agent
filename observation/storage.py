"""轨迹数据存储管理"""
import json
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import ExecutionTrace, ExecutionStep
from config import get_settings


class TraceStorage:
    """轨迹数据存储管理器"""
    
    def __init__(self):
        self.settings = get_settings()
        self.data_dir = Path(self.settings.data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        # 数据库文件路径
        self.db_path = self.data_dir / "traces.db"
        self.json_backup_path = self.data_dir / "traces_backup.json"
        
        # 初始化数据库
        self._init_database()
    
    def _init_database(self) -> None:
        """初始化SQLite数据库"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS execution_traces (
                    trace_id TEXT PRIMARY KEY,
                    task TEXT NOT NULL,
                    start_time TEXT NOT NULL,
                    end_time TEXT,
                    final_result TEXT,
                    success BOOLEAN,
                    total_duration REAL,
                    total_tokens INTEGER,
                    total_steps INTEGER,
                    metadata TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS execution_steps (
                    step_id TEXT PRIMARY KEY,
                    trace_id TEXT NOT NULL,
                    step_number INTEGER NOT NULL,
                    timestamp TEXT NOT NULL,
                    thought TEXT,
                    action_tool_name TEXT,
                    action_parameters TEXT,
                    action_result TEXT,
                    action_success BOOLEAN,
                    action_error_message TEXT,
                    action_duration REAL,
                    observation TEXT,
                    duration REAL,
                    tokens_used INTEGER,
                    agent_state TEXT,
                    context TEXT,
                    FOREIGN KEY (trace_id) REFERENCES execution_traces (trace_id)
                )
            """)
            
            # 创建索引
            conn.execute("CREATE INDEX IF NOT EXISTS idx_traces_start_time ON execution_traces(start_time)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_traces_success ON execution_traces(success)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_steps_trace_id ON execution_steps(trace_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_steps_step_number ON execution_steps(step_number)")
            
            conn.commit()
    
    def save_trace(self, trace: ExecutionTrace) -> bool:
        """保存执行轨迹"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # 保存轨迹主记录
                conn.execute("""
                    INSERT OR REPLACE INTO execution_traces 
                    (trace_id, task, start_time, end_time, final_result, success, 
                     total_duration, total_tokens, total_steps, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    trace.trace_id,
                    trace.task,
                    trace.start_time.isoformat(),
                    trace.end_time.isoformat() if trace.end_time else None,
                    trace.final_result,
                    trace.success,
                    trace.total_duration,
                    trace.total_tokens,
                    trace.total_steps,
                    json.dumps(trace.metadata, ensure_ascii=False)
                ))
                
                # 删除旧的步骤记录
                conn.execute("DELETE FROM execution_steps WHERE trace_id = ?", (trace.trace_id,))
                
                # 保存执行步骤
                for step in trace.steps:
                    self._save_step(conn, trace.trace_id, step)
                
                conn.commit()
                
            # 同时保存JSON备份
            self._save_json_backup(trace)
            
            return True
            
        except Exception as e:
            print(f"保存轨迹失败: {str(e)}")
            return False
    
    def _save_step(self, conn: sqlite3.Connection, trace_id: str, step: ExecutionStep) -> None:
        """保存执行步骤"""
        conn.execute("""
            INSERT INTO execution_steps 
            (step_id, trace_id, step_number, timestamp, thought, 
             action_tool_name, action_parameters, action_result, action_success, 
             action_error_message, action_duration, observation, duration, 
             tokens_used, agent_state, context)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            step.step_id,
            trace_id,
            step.step_number,
            step.timestamp.isoformat(),
            step.thought,
            step.action.tool_name if step.action else None,
            json.dumps(step.action.parameters, ensure_ascii=False) if step.action else None,
            step.action.result if step.action else None,
            step.action.success if step.action else None,
            step.action.error_message if step.action else None,
            step.action.duration if step.action else None,
            step.observation,
            step.duration,
            step.tokens_used,
            json.dumps(step.agent_state, ensure_ascii=False),
            json.dumps(step.context, ensure_ascii=False)
        ))
    
    def load_trace(self, trace_id: str) -> Optional[ExecutionTrace]:
        """加载执行轨迹"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                # 加载轨迹主记录
                trace_row = conn.execute("""
                    SELECT * FROM execution_traces WHERE trace_id = ?
                """, (trace_id,)).fetchone()
                
                if not trace_row:
                    return None
                
                # 创建轨迹对象
                trace = ExecutionTrace(
                    task=trace_row['task'],
                    start_time=datetime.fromisoformat(trace_row['start_time']),
                    final_result=trace_row['final_result'] or "",
                    success=bool(trace_row['success']),
                    total_duration=trace_row['total_duration'] or 0,
                    total_tokens=trace_row['total_tokens'] or 0,
                    total_steps=trace_row['total_steps'] or 0,
                    metadata=json.loads(trace_row['metadata'] or '{}')
                )
                
                trace.trace_id = trace_row['trace_id']
                if trace_row['end_time']:
                    trace.end_time = datetime.fromisoformat(trace_row['end_time'])
                
                # 加载执行步骤
                steps_rows = conn.execute("""
                    SELECT * FROM execution_steps 
                    WHERE trace_id = ? 
                    ORDER BY step_number
                """, (trace_id,)).fetchall()
                
                trace.steps = [self._load_step_from_row(row) for row in steps_rows]
                
                return trace
                
        except Exception as e:
            print(f"加载轨迹失败: {str(e)}")
            return None
    
    def _load_step_from_row(self, row: sqlite3.Row) -> ExecutionStep:
        """从数据库行创建执行步骤对象"""
        step = ExecutionStep(
            step_number=row['step_number'],
            timestamp=datetime.fromisoformat(row['timestamp']),
            thought=row['thought'] or "",
            observation=row['observation'] or "",
            duration=row['duration'] or 0,
            tokens_used=row['tokens_used'] or 0,
            agent_state=json.loads(row['agent_state'] or '{}'),
            context=json.loads(row['context'] or '{}')
        )
        
        step.step_id = row['step_id']
        
        # 重建工具调用对象
        if row['action_tool_name']:
            from core.models import ToolCall
            step.action = ToolCall(
                tool_name=row['action_tool_name'],
                parameters=json.loads(row['action_parameters'] or '{}'),
                result=row['action_result'],
                success=bool(row['action_success']),
                error_message=row['action_error_message'],
                duration=row['action_duration'] or 0
            )
        
        return step
    
    def get_all_traces(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """获取所有轨迹的摘要信息"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                rows = conn.execute("""
                    SELECT trace_id, task, start_time, end_time, final_result, 
                           success, total_duration, total_tokens, total_steps
                    FROM execution_traces 
                    ORDER BY start_time DESC 
                    LIMIT ? OFFSET ?
                """, (limit, offset)).fetchall()
                
                return [dict(row) for row in rows]
                
        except Exception as e:
            print(f"获取轨迹列表失败: {str(e)}")
            return []
    
    def search_traces(self, query: str, success_only: bool = None, 
                     start_date: str = None, end_date: str = None) -> List[Dict[str, Any]]:
        """搜索轨迹"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                sql = """
                    SELECT trace_id, task, start_time, end_time, final_result, 
                           success, total_duration, total_tokens, total_steps
                    FROM execution_traces 
                    WHERE 1=1
                """
                params = []
                
                if query:
                    sql += " AND (task LIKE ? OR final_result LIKE ?)"
                    params.extend([f"%{query}%", f"%{query}%"])
                
                if success_only is not None:
                    sql += " AND success = ?"
                    params.append(success_only)
                
                if start_date:
                    sql += " AND start_time >= ?"
                    params.append(start_date)
                
                if end_date:
                    sql += " AND start_time <= ?"
                    params.append(end_date)
                
                sql += " ORDER BY start_time DESC LIMIT 100"
                
                rows = conn.execute(sql, params).fetchall()
                return [dict(row) for row in rows]
                
        except Exception as e:
            print(f"搜索轨迹失败: {str(e)}")
            return []
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取存储统计信息"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # 基本统计
                total_traces = conn.execute("SELECT COUNT(*) FROM execution_traces").fetchone()[0]
                successful_traces = conn.execute("SELECT COUNT(*) FROM execution_traces WHERE success = 1").fetchone()[0]
                total_steps = conn.execute("SELECT COUNT(*) FROM execution_steps").fetchone()[0]
                
                # 时间统计
                duration_stats = conn.execute("""
                    SELECT AVG(total_duration), MIN(total_duration), MAX(total_duration)
                    FROM execution_traces WHERE total_duration > 0
                """).fetchone()
                
                # Token统计
                token_stats = conn.execute("""
                    SELECT SUM(total_tokens), AVG(total_tokens), MAX(total_tokens)
                    FROM execution_traces WHERE total_tokens > 0
                """).fetchone()
                
                # 最近活动
                recent_activity = conn.execute("""
                    SELECT COUNT(*) FROM execution_traces 
                    WHERE start_time >= datetime('now', '-24 hours')
                """).fetchone()[0]
                
                return {
                    "total_traces": total_traces,
                    "successful_traces": successful_traces,
                    "success_rate": successful_traces / total_traces if total_traces > 0 else 0,
                    "total_steps": total_steps,
                    "average_steps_per_trace": total_steps / total_traces if total_traces > 0 else 0,
                    "duration_stats": {
                        "average": duration_stats[0] if duration_stats[0] else 0,
                        "minimum": duration_stats[1] if duration_stats[1] else 0,
                        "maximum": duration_stats[2] if duration_stats[2] else 0
                    },
                    "token_stats": {
                        "total": token_stats[0] if token_stats[0] else 0,
                        "average": token_stats[1] if token_stats[1] else 0,
                        "maximum": token_stats[2] if token_stats[2] else 0
                    },
                    "recent_activity": recent_activity,
                    "database_size": self._get_database_size()
                }
                
        except Exception as e:
            print(f"获取统计信息失败: {str(e)}")
            return {"error": str(e)}
    
    def delete_trace(self, trace_id: str) -> bool:
        """删除轨迹"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # 删除步骤
                conn.execute("DELETE FROM execution_steps WHERE trace_id = ?", (trace_id,))
                # 删除轨迹
                conn.execute("DELETE FROM execution_traces WHERE trace_id = ?", (trace_id,))
                conn.commit()
                
                return True
                
        except Exception as e:
            print(f"删除轨迹失败: {str(e)}")
            return False
    
    def cleanup_old_traces(self, days: int = 30) -> int:
        """清理旧轨迹"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # 获取要删除的轨迹ID
                old_traces = conn.execute("""
                    SELECT trace_id FROM execution_traces 
                    WHERE start_time < datetime('now', '-{} days')
                """.format(days)).fetchall()
                
                deleted_count = 0
                for (trace_id,) in old_traces:
                    if self.delete_trace(trace_id):
                        deleted_count += 1
                
                # 清理数据库
                conn.execute("VACUUM")
                
                return deleted_count
                
        except Exception as e:
            print(f"清理旧轨迹失败: {str(e)}")
            return 0
    
    def export_traces(self, output_path: str, trace_ids: List[str] = None) -> bool:
        """导出轨迹数据"""
        try:
            export_data = []
            
            if trace_ids:
                # 导出指定轨迹
                for trace_id in trace_ids:
                    trace = self.load_trace(trace_id)
                    if trace:
                        export_data.append(self._trace_to_dict(trace))
            else:
                # 导出所有轨迹
                all_traces = self.get_all_traces(limit=1000)
                for trace_summary in all_traces:
                    trace = self.load_trace(trace_summary['trace_id'])
                    if trace:
                        export_data.append(self._trace_to_dict(trace))
            
            # 保存到文件
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2, default=str)
            
            return True
            
        except Exception as e:
            print(f"导出轨迹失败: {str(e)}")
            return False
    
    def import_traces(self, input_path: str) -> int:
        """导入轨迹数据"""
        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            imported_count = 0
            for trace_dict in import_data:
                trace = self._dict_to_trace(trace_dict)
                if trace and self.save_trace(trace):
                    imported_count += 1
            
            return imported_count
            
        except Exception as e:
            print(f"导入轨迹失败: {str(e)}")
            return 0
    
    def _save_json_backup(self, trace: ExecutionTrace) -> None:
        """保存JSON备份"""
        try:
            backup_data = []
            
            # 加载现有备份
            if self.json_backup_path.exists():
                with open(self.json_backup_path, 'r', encoding='utf-8') as f:
                    backup_data = json.load(f)
            
            # 更新或添加轨迹
            trace_dict = self._trace_to_dict(trace)
            
            # 查找现有记录
            for i, existing_trace in enumerate(backup_data):
                if existing_trace.get('trace_id') == trace.trace_id:
                    backup_data[i] = trace_dict
                    break
            else:
                backup_data.append(trace_dict)
            
            # 保存备份
            with open(self.json_backup_path, 'w', encoding='utf-8') as f:
                json.dump(backup_data, f, ensure_ascii=False, indent=2, default=str)
                
        except Exception as e:
            print(f"保存JSON备份失败: {str(e)}")
    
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
    
    def _dict_to_trace(self, trace_dict: Dict[str, Any]) -> Optional[ExecutionTrace]:
        """将字典转换为轨迹对象"""
        try:
            trace = ExecutionTrace(
                task=trace_dict.get("task", ""),
                start_time=datetime.fromisoformat(trace_dict.get("start_time", datetime.now().isoformat())),
                final_result=trace_dict.get("final_result", ""),
                success=trace_dict.get("success", False),
                total_duration=trace_dict.get("total_duration", 0),
                total_tokens=trace_dict.get("total_tokens", 0),
                total_steps=trace_dict.get("total_steps", 0),
                metadata=trace_dict.get("metadata", {})
            )
            
            trace.trace_id = trace_dict.get("trace_id", trace.trace_id)
            if trace_dict.get("end_time"):
                trace.end_time = datetime.fromisoformat(trace_dict["end_time"])
            
            # 重建步骤对象（简化版本）
            steps_data = trace_dict.get("steps", [])
            for step_dict in steps_data:
                step = ExecutionStep(
                    step_number=step_dict.get("step_number", 0),
                    timestamp=datetime.fromisoformat(step_dict.get("timestamp", datetime.now().isoformat())),
                    thought=step_dict.get("thought", ""),
                    observation=step_dict.get("observation", ""),
                    duration=step_dict.get("duration", 0),
                    tokens_used=step_dict.get("tokens_used", 0),
                    agent_state=step_dict.get("agent_state", {}),
                    context=step_dict.get("context", {})
                )
                step.step_id = step_dict.get("step_id", step.step_id)
                trace.steps.append(step)
            
            return trace
            
        except Exception as e:
            print(f"转换轨迹字典失败: {str(e)}")
            return None
    
    def _get_database_size(self) -> Dict[str, Any]:
        """获取数据库大小信息"""
        try:
            db_size = self.db_path.stat().st_size if self.db_path.exists() else 0
            backup_size = self.json_backup_path.stat().st_size if self.json_backup_path.exists() else 0
            
            return {
                "database_bytes": db_size,
                "database_mb": round(db_size / (1024 * 1024), 2),
                "backup_bytes": backup_size,
                "backup_mb": round(backup_size / (1024 * 1024), 2),
                "total_mb": round((db_size + backup_size) / (1024 * 1024), 2)
            }
            
        except Exception as e:
            return {"error": str(e)}
