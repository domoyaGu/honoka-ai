# @honoka/api-java

Honoka **唯一后端**：Spring Boot 3，共用仓根 `data/uploads`。

选型：[docs/后端Java选型.md](../../docs/后端Java选型.md)

## 环境

- **JDK 17+**
- **Maven 3.9+**（或 IDE 自带）

```bash
java -version   # 应显示 17+
mvn -version
```

## 启动

仓库根目录：

```bash
npm run dev:api-java
```

或：

```bash
cd apps/api-java
mvn spring-boot:run
```

- Health：http://127.0.0.1:8788/health  
- 端口：`API_PORT`（默认 8788）  
- 上传目录：`honoka.uploads-dir`（默认 `../../data/uploads`）

## 接口一览

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查（无 code 包装） |
| GET | `/docs` | 列表 |
| POST | `/docs/upload` | 字段名 `file`，仅 md/txt |
| DELETE | `/docs/{id}` | 删除 |
| GET | `/docs/{id}/raw` | 原文 |
| POST | `/rag/rebuild` | 重建索引 |
| GET | `/rag/stats` | 索引统计 |
| GET | `/rag/search` | 检索调试 |
| GET | `/chat/llm-status` | 是否已配 OPENAI_*（无 Key 明文） |
| POST | `/chat/stream` | **真模型**对话 SSE |
| POST | `/chat/rag-stream` | **真模型** RAG SSE |
| POST | `/chat/mock-stream` | Mock SSE |
| POST | `/chat/rag-mock-stream` | RAG Mock SSE |
| POST | `/chat/agent-mock-stream` | Agent Mock SSE（含股票工具轨迹 / HITL pending） |
| GET | `/chat/agent/tools` | Agent 工具白名单 |
| POST | `/chat/agent/approve` | HITL：同意/拒绝写工具 `{runId,stepIndex,decision}` |

股票模拟盘工具代理本地 `tools/stock-signal`（`STOCK_SIGNAL_BASE_URL`，默认 `http://127.0.0.1:8765`）。  
真模型：根 `.env` 填 `OPENAI_API_BASE` / `OPENAI_API_KEY` / `OPENAI_MODEL`（可用 Ollama）。  
Embedding：`OPENAI_EMBEDDING_MODEL`；`POST /rag/rebuild` 写入 `data/index/embeddings.json`。  
业务包装：`{ "code": 200, "data": ..., "message": "ok" }`。
