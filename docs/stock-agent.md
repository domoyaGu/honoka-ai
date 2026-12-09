# 股票模拟盘 Agent（第 3 跳）

> 服从 `ROADMAP.md` 第 3 跳；策略细节见 `tools/stock-signal/`（扁平 v5b）。

## 为什么要 Agent，而不是只开 Flask 页？

- **工具轨迹**：面试能讲「规划 → 调工具 → 综合」；对话页看得见每一步。
- **HITL**：买卖改状态是写操作，错误代价高 → 必须人批，符合仓规「无评测不上复杂自治」。
- **边界清晰**：Agent **不改** v5b 参数，只编排；执行仍在 `tools/stock-signal`。

## 数据流

```
对话 Agent 模式
  → Java AgentOrchestrator（白名单 + Mock 意图分流）
  → 只读：StockSignalClient → Flask GET ?summary=1
  → 写：pending_approval → 前端同意 → POST /chat/agent/approve
  → Flask POST /api/paper/tick|reset|toggle
```

配置：`STOCK_SIGNAL_BASE_URL`（默认 `http://127.0.0.1:8765`），密钥不进 `VITE_`。

## 工具表

| 工具 | 风险 | 行为 |
|------|------|------|
| `stock_market` | 读 | 大盘 + 建仓窗 |
| `stock_paper` | 读 | 现金 / 持仓 / 权益 |
| `stock_signals` | 读 | 可买 / 可开仓摘要 |
| `stock_paper_tick` | 写 | v5b 日终 tick，HITL |
| `stock_paper_reset` | 写 | 重置模拟盘，HITL |
| `stock_paper_toggle` | 写 | 开关，HITL |
| `rag_stats` / `search_docs` | 读 | 非股票意图仍走 RAG Mock |

## 演示脚本

1. 起 `python tools/stock-signal/app.py`、Java API、web。
2. 「看下大盘和模拟盘持仓」→ 只读轨迹。
3. 「帮我 tick 一笔」→ pending → 拒绝则不变；再同意 → 见 `executed` 与 actions。

## 刻意不做

定时全自动 tick、真券商、让 Agent 自改策略参数。
