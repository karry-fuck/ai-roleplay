#!/usr/bin/env python3
"""
Ollama 监控工具 - 可以通过浏览器查看
"""

import http.server
import socketserver
import json
import urllib.request
import threading
import time
from pathlib import Path

class OllamaMonitorHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.serve_homepage()
        elif self.path == '/status':
            self.serve_status()
        else:
            super().do_GET()

    def serve_homepage(self):
        """监控主页"""
        html_content = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Ollama 监控页面</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
            text-align: center;
        }
        .status {
            padding: 10px;
            margin: 10px 0;
            border-radius: 4px;
        }
        .status.up {
            background-color: #d4edda;
            border: 1px solid #c3e6cb;
            color: #155724;
        }
        .status.down {
            background-color: #f8d7da;
            border: 1px solid #f5c6cb;
            color: #721c24;
        }
        .model-list {
            list-style: none;
            padding: 0;
        }
        .model-item {
            background: #f8f9fa;
            margin: 5px 0;
            padding: 10px;
            border-radius: 4px;
            border-left: 4px solid #007bff;
        }
        .refresh-btn {
            background: #007bff;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 4px;
            cursor: pointer;
            font-size: 16px;
        }
        .refresh-btn:hover {
            background: #0056b3;
        }
        #log-container {
            background: #2d2d2d;
            color: #f8f8f2;
            padding: 15px;
            border-radius: 4px;
            font-family: monospace;
            height: 300px;
            overflow-y: auto;
            margin-top: 20px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Ollama 监控页面</h1>

        <button class="refresh-btn" onclick="refreshStatus()">刷新状态</button>

        <div id="status-container">
            <h2>服务状态</h2>
            <div id="ollama-status" class="status checking">检查中...</div>

            <h2>加载的模型</h2>
            <ul id="model-list" class="model-list">
                <li>加载中...</li>
            </ul>
        </div>

        <div>
            <h2>实时日志</h2>
            <div id="log-container">
                <div>等待日志...</div>
            </div>
        </div>
    </div>

    <script>
        let logUpdateInterval;

        function refreshStatus() {
            const statusEl = document.getElementById('ollama-status');
            const modelListEl = document.getElementById('model-list');

            statusEl.textContent = '检查中...';
            statusEl.className = 'status checking';
            modelListEl.innerHTML = '<li>加载中...</li>';

            fetch('/status')
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        statusEl.textContent = '✓ Ollama 服务正常运行';
                        statusEl.className = 'status up';

                        // 更新模型列表
                        modelListEl.innerHTML = '';
                        data.models.forEach(model => {
                            const li = document.createElement('li');
                            li.className = 'model-item';
                            li.innerHTML = `
                                <strong>${model.name}</strong><br>
                                大小: ${(model.size / 1024 / 1024 / 1024).toFixed(2)} GB<br>
                                参数: ${model.details.parameter_size}<br>
                                量化: ${model.details.quantization_level}
                            `;
                            modelListEl.appendChild(li);
                        });
                    } else {
                        statusEl.textContent = '✗ Ollama 服务未响应';
                        statusEl.className = 'status down';
                        modelListEl.innerHTML = '<li>无法获取模型列表</li>';
                    }
                })
                .catch(error => {
                    statusEl.textContent = '✗ 无法连接到 Ollama';
                    statusEl.className = 'status down';
                    modelListEl.innerHTML = '<li>连接错误</li>';
                    console.error('Error:', error);
                });
        }

        function updateLog() {
            // 创建新的 fetch 请求来获取当前处理的日志
            fetch('/status')
                .then(response => response.json())
                .then(data => {
                    if (data.log) {
                        const logContainer = document.getElementById('log-container');
                        logContainer.innerHTML = data.log
                            .split('\n')
                            .map(line => `<div>${line}</div>`)
                            .join('');
                        logContainer.scrollTop = logContainer.scrollHeight;
                    }
                });
        }

        // 页面加载时刷新状态
        window.onload = function() {
            refreshStatus();
            // 每5秒更新一次日志
            logUpdateInterval = setInterval(updateLog, 5000);
        };

        // 页面关闭时清除定时器
        window.onbeforeunload = function() {
            if (logUpdateInterval) {
                clearInterval(logUpdateInterval);
            }
        };
    </script>
</body>
</html>
        """

        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html_content.encode('utf-8'))

    def serve_status(self):
        """返回状态信息"""
        status_info = {
            "success": False,
            "models": [],
            "log": "暂无日志"
        }

        try:
            # 获取 Ollama 状态
            response = urllib.request.urlopen('http://localhost:11434/api/tags', timeout=5)
            data = json.loads(response.read().decode('utf-8'))
            status_info["success"] = True
            status_info["models"] = data["models"]

            # 读取临时文件中的进度
            temp_chunks = Path("temp_chunks")
            if temp_chunks.exists():
                chunk_files = sorted(temp_chunks.glob("chunk_*.txt"))
                processed_files = Path("temp_output").glob("chunk_*.json") if Path("temp_output").exists() else []

                status_info["log"] = f"""
处理进度:
- 总共 {len(chunk_files)} 个 chunks
- 已处理 {len(list(processed_files))} 个 chunks
- 当前正在处理 chunk_{len(list(processed_files)) + 1:03d}.txt
"""
        except Exception as e:
            status_info["error"] = str(e)
            status_info["log"] = f"错误: {str(e)}"

        self.send_response(200)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(status_info, ensure_ascii=False).encode('utf-8'))

def start_monitor_server(port=8080):
    """启动监控服务器"""
    with socketserver.TCPServer(("", port), OllamaMonitorHandler) as httpd:
        print(f"监控服务器已启动: http://localhost:{port}")
        print("按 Ctrl+C 停止服务器")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n服务器已停止")

if __name__ == "__main__":
    start_monitor_server()