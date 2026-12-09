# 主线与买入点工具（tools/stock-signal）

对应盘中短线对话约定：自选池 + 买法 A/B，并增加「当月主线 vs 今日热度」板块视图。

## 位置

`tools/stock-signal/` — Flask 本地服务。

## 板块主线

- 配置：`sectors.json`（`month_role` + 东方财富 `BK*` + 龙头样本）
- 引擎：`sector_engine.py`（板块涨幅/涨跌比 + 龙头是否站开）
- 接口：`GET /api/sectors`（含今日概念热度榜；热度≠主线）

11 月默认叙事：PCB + CPO/光模块为主线；煤炭/航天为支线；影视传媒为情绪。

## 自选信号

- **A**：洗到支撑后再收回 `reclaim`
- **B**：红盘站开盘/均价 + 浅回 + 涨幅未末端
- **不买**：近涨停或 ≥7% 贴今高

## 模拟盘

`paper_trade.py` + `GET/POST /api/paper*`：初始 30 万，T+1。

- 大盘环境（`market_regime.py`：连续性/均线/短线展望）→ 建仓（`build_window.py`）→ 个股 A/B
- 页面顶部显示大盘状态 + 可建仓/禁止建仓；卖出看结构破坏与止损；状态落盘 `paper_state.json`

## 启动

见 `tools/stock-signal/README.md`。
