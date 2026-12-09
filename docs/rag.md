# RAG：切片 · 混合检索 · 引用（本仓实现）

> 服从 `ROADMAP.md` **第 2 跳**。已支持真 Embedding（OpenAI 兼容）；无 Key 时回退 n-gram。

## 1. 数据流

```
samples/ + uploads/
  → TextChunker
  → data/index/chunks.json
  →（有 Key）POST /embeddings → embeddings.json
  → HybridRetriever（keyword | vector | hybrid）
  → RagPromptBuilder
  → SSE：meta 引用 → chunk → done
```

Agent 路径额外：`tool` 事件（`search_docs` / `rag_stats`）→ 同上。

## 2. 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/chat/rag-stream` | **真模型** RAG |
| POST | `/chat/rag-mock-stream` | RAG Mock 流式 |
| POST | `/chat/agent-mock-stream` | Agent：先 tool 再回答 |
| POST | `/chat/mock-stream` | 纯 Mock |
| GET | `/chat/agent/tools` | 工具白名单 |
| POST | `/rag/rebuild` | 重建切片 +（有 Key）Embedding |
| GET | `/rag/stats` | chunkCount / denseReady / model |
| GET | `/rag/search?q=&k=&mode=` | mode=`keyword`/`vector`/`hybrid` |

## 3. 检索模式

- **keyword**：词 / bigram 出现次数。  
- **vector / hybrid**：有 `embeddings.json` 时用**真稠密余弦**；否则字符 n-gram 占位。  
- **hybrid**：归一化关键词分 + 向量余弦加权（默认 `HONOKA_RAG_MODE=hybrid`）。

配置：`OPENAI_API_KEY` + `OPENAI_EMBEDDING_MODEL`（默认 `text-embedding-3-small`；Ollama 可用 `nomic-embed-text`）。  
换 Milvus：保持 `Citation` 与 SSE，只换 `EmbeddingStore` 存储。

## 4. 手测

1. 根目录 `.env` 填 `OPENAI_*`（可选 Embedding 模型名）  
2. `npm run dev:api-java` → `POST /rag/rebuild` → 看返回 `denseReady`  
3. `GET /rag/stats` 应有 `vectorCount`  
4. `GET /rag/search?q=后端推荐&mode=hybrid`  
5. 前端「真·RAG」提问；无 Key 用「RAG Mock」  
6. `npm run eval:rag`（黄金问关键词命中率）  
7. Python lab：`cd apps/py-labs && python agent_rag_lab.py`

## 5. 代码位置

| 端 | 路径 |
|----|------|
| Java | `rag/*`，`agent/AgentOrchestrator`，`ChatController` |
| 前端 | `useMockChatStream.ts`，`views/chat/index.vue` |
| Python | `apps/py-labs/` |
| 评测 | `fixtures/golden-questions.json` |
