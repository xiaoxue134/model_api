# 本地大模型 Chat Web UI

类似 ChatGPT 的纯前端聊天界面，对接本地 FastAPI 大模型服务。

## 启动步骤

1. 启动后端 API（确保模型已下载）：

```bash
cd Codes/00-model-download
python local_llm_api.py
```

2. 打开前端：

直接双击 `Codes/04-chat-webui/index.html`，或使用任意静态服务器：

```bash
cd Codes/04-chat-webui
python -m http.server 8080
```

然后访问 http://localhost:8080。

## 功能

- 多轮对话历史管理
- 流式输出（打字机效果）
- 停止生成 / 重新生成
- 文件上传（前端展示）
- Markdown 渲染
- localStorage 本地持久化
