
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
        