# 自选股买入点助手 — 本地 Flask
# 现行默认扁平：不求主线、不看大盘门；强势股多观察+多指标可直接买（主线引擎仍保留可切）
from __future__ import annotations

import json
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from build_window import assess_build_window
from eastmoney import fetch_board_map, fetch_concept_hot, fetch_market_indexes, fetch_quotes
from mainline_engine import annotate_stocks_for_mainline, detect_and_apply
from market_regime import assess_market_regime
from paper_trade import (
    INITIAL_CASH,
    execute_tick,
    load_state,
    normalize_initial_cash,
    portfolio_snapshot,
    reset_state,
    save_state,
)
from sector_engine import evaluate_sector, rank_hot_boards, tag_sector_ok
from signal_engine import evaluate


def load_market_regime() -> dict:
    return assess_market_regime(fetch_market_indexes())

ROOT = Path(__file__).resolve().parent
WATCHLIST_PATH = ROOT / "watchlist.json"
SECTORS_PATH = ROOT / "sectors.json"

# 每次刷新由 detect_and_apply 写入；默认先扁平，避免冷启动误开主线窗
RUNTIME: dict = {
    "flat": True,
    "mode": "flat",
    "thesis": "等待盘面识别主线…",
    "main_ids": [],
    "follow_ids": [],
    "pending_switch": None,
}

app = Flask(__name__, static_folder=str(ROOT / "static"), static_url_path="")


def load_sectors_config() -> dict:
    if not SECTORS_PATH.exists():
        return {"month": "", "thesis": "", "sectors": []}
    return json.loads(SECTORS_PATH.read_text(encoding="utf-8"))


def load_watchlist() -> list[dict]:
    if not WATCHLIST_PATH.exists():
        return []
    data = json.loads(WATCHLIST_PATH.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data
    return data.get("stocks", [])


def save_watchlist(stocks: list[dict]) -> None:
    payload = {
        "updated": __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M"),
        "stocks": stocks,
    }
    WATCHLIST_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _flat() -> bool:
    return bool(RUNTIME.get("flat", True))


def build_signal_rows(stocks: list[dict], quotes: dict) -> list[dict]:
    rows = []
    for s in stocks:
        q = quotes.get(s["code"])
        if s.get("disabled"):
            rows.append({"stock": s, "quote": None, "signal": evaluate({}, s)})
            continue
        if not q or not q.get("price"):
            rows.append(
                {
                    "stock": s,
                    "quote": None,
                    "signal": {
                        "action": "观望",
                        "method": None,
                        "score": 0,
                        "title": "行情暂不可用",
                        "reason": "盘前/停牌或接口返回空值，稍后刷新",
                        "levels": {},
                    },
                }
            )
            continue
        rows.append({"stock": s, "quote": q, "signal": evaluate(q, s)})
    rows.sort(key=lambda r: (-(r["signal"].get("score") or 0), r["stock"]["code"]))
    return rows


def build_sector_rows() -> tuple[list[dict], list[dict], dict]:
    cfg = load_sectors_config()
    sectors = cfg.get("sectors") or []
    board_codes = [s.get("board") for s in sectors if s.get("board")]
    leader_codes: list[str] = []
    for s in sectors:
        leader_codes.extend(s.get("leaders") or [])
    leader_codes = list(dict.fromkeys(leader_codes))

    boards = fetch_board_map(board_codes) if board_codes else {}
    leaders = fetch_quotes(leader_codes) if leader_codes else {}
    hot_raw = fetch_concept_hot(18)

    rows = []
    for s in sectors:
        board = boards.get((s.get("board") or "").upper())
        # 先按观察算强度，再由 detect_and_apply 动态升格主线/跟风
        s_eval = {**s, "month_role": "观察"}
        rows.append(evaluate_sector(s_eval, board, leaders))

    rows.sort(key=lambda r: -(r.get("live_score") or 0))
    ml = detect_and_apply(rows, persist=True)
    RUNTIME.update(
        {
            "flat": ml.get("flat", True),
            "mode": ml.get("mode") or "flat",
            "thesis": ml.get("thesis") or "",
            "main_ids": ml.get("main_ids") or [],
            "follow_ids": ml.get("follow_ids") or [],
            "pending_switch": ml.get("pending_switch"),
        }
    )
    cfg = {
        **cfg,
        "mode": ml.get("mode") or "flat",
        "thesis": ml.get("thesis") or cfg.get("thesis") or "",
        "dynamic_mainline": ml,
    }
    return rows, rank_hot_boards(hot_raw, 12), cfg


def _assess_build(sector_rows: list[dict], market: dict) -> dict:
    return assess_build_window(sector_rows, market, flat=_flat())


def _mainline_payload() -> dict:
    return {
        "mode": RUNTIME.get("mode"),
        "flat": _flat(),
        "thesis": RUNTIME.get("thesis"),
        "main_ids": RUNTIME.get("main_ids") or [],
        "follow_ids": RUNTIME.get("follow_ids") or [],
        "pending_switch": RUNTIME.get("pending_switch"),
    }


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/watchlist")
def api_watchlist():
    return jsonify({"stocks": load_watchlist()})


@app.post("/api/watchlist")
def api_add():
    body = request.get_json(force=True) or {}
    code = str(body.get("code", "")).strip()
    name = str(body.get("name", "")).strip() or code
    if len(code) != 6 or not code.isdigit():
        return jsonify({"ok": False, "error": "code 须为6位数字"}), 400
    stocks = load_watchlist()
    for s in stocks:
        if s["code"] == code:
            return jsonify({"ok": False, "error": "已在自选"}), 400
    stocks.append(
        {
            "code": code,
            "name": name,
            "market": body.get("market") or ("SH" if code.startswith("6") else "SZ"),
            "tags": body.get("tags") or ["自选"],
            "support": body.get("support"),
            "reclaim": body.get("reclaim"),
            "breakout": body.get("breakout"),
            "notes": body.get("notes") or "",
            "disabled": False,
        }
    )
    save_watchlist(stocks)
    return jsonify({"ok": True, "stocks": stocks})


@app.patch("/api/watchlist/<code>")
def api_patch(code: str):
    body = request.get_json(force=True) or {}
    stocks = load_watchlist()
    found = False
    for s in stocks:
        if s["code"] == code:
            for k in ("name", "tags", "support", "reclaim", "breakout", "notes", "disabled", "market"):
                if k in body:
                    s[k] = body[k]
            found = True
            break
    if not found:
        return jsonify({"ok": False, "error": "未找到"}), 404
    save_watchlist(stocks)
    return jsonify({"ok": True, "stocks": stocks})


@app.delete("/api/watchlist/<code>")
def api_delete(code: str):
    stocks = [s for s in load_watchlist() if s["code"] != code]
    save_watchlist(stocks)
    return jsonify({"ok": True, "stocks": stocks})


def _want_summary() -> bool:
    """Agent 联调：?summary=1 返回截断 JSON，降低 SSE/轨迹体积。"""
    v = str(request.args.get("summary") or "").strip().lower()
    return v in ("1", "true", "yes")


def _market_brief(market: dict | None) -> dict:
    if not market:
        return {}
    return {
        "regime": market.get("regime"),
        "score": market.get("score"),
        "allow_build": market.get("allow_build"),
        "size_cap": market.get("size_cap"),
        "bias": market.get("bias"),
        "outlook": market.get("outlook"),
    }


def _build_brief(build: dict | None) -> dict:
    if not build:
        return {}
    return {
        "allow": build.get("allow"),
        "reason": build.get("reason"),
        "size_factor": build.get("size_factor"),
        "label": build.get("label"),
    }


def _open_note(build: dict, buy: bool) -> str:
    if buy and not build.get("allow"):
        return f"有买点但不可建仓：{build.get('reason')}"
    if build.get("allow") and buy:
        if _flat():
            return "扁平：强势个股可买（A/B+指标+观察；不看大盘门）"
        return "主线窗：大盘允许 + 主线达标 + 个股买点"
    return ""


@app.get("/api/signals")
def api_signals():
    stocks = load_watchlist()
    active = [s for s in stocks if not s.get("disabled")]
    codes = [s["code"] for s in active]
    try:
        quotes = fetch_quotes(codes) if codes else {}
        sector_rows, _hot, _cfg = build_sector_rows()
        market = load_market_regime()
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 502
    stocks = annotate_stocks_for_mainline(stocks, sector_rows, flat=_flat())
    if _flat():
        tag_sector_ok(stocks, sector_rows)
    build = _assess_build(sector_rows, market)
    rows = build_signal_rows(stocks, quotes)
    for r in rows:
        sig = r.get("signal") or {}
        buy = sig.get("action") == "可买"
        r["can_open"] = bool(build.get("allow") and buy)
        r["open_note"] = _open_note(build, buy)
    if _want_summary():
        openable = []
        buy_count = 0
        for r in rows:
            sig = r.get("signal") or {}
            stock = r.get("stock") or {}
            if sig.get("action") == "可买":
                buy_count += 1
            if r.get("can_open"):
                openable.append(
                    {
                        "code": stock.get("code"),
                        "name": stock.get("name"),
                        "score": sig.get("score"),
                        "method": sig.get("method"),
                        "pct": (r.get("quote") or {}).get("pct"),
                    }
                )
            if len(openable) >= 8:
                break
        return jsonify(
            {
                "ok": True,
                "summary": True,
                "flat": _flat(),
                "mainline": _mainline_payload(),
                "market": _market_brief(market),
                "build": _build_brief(build),
                "buyCount": buy_count,
                "openable": openable,
            }
        )
    return jsonify(
        {
            "ok": True,
            "build": build,
            "market": market,
            "flat": _flat(),
            "mainline": _mainline_payload(),
            "rows": rows,
        }
    )


@app.get("/api/sectors")
def api_sectors():
    try:
        rows, hot, cfg = build_sector_rows()
        market = load_market_regime()
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 502
    build = _assess_build(rows, market)
    if _want_summary():
        return jsonify(
            {
                "ok": True,
                "summary": True,
                "month": cfg.get("month"),
                "mode": cfg.get("mode") or ("flat" if _flat() else "mainline"),
                "flat": _flat(),
                "mainline": _mainline_payload(),
                "market": _market_brief(market),
                "build": _build_brief(build),
                "hotTop": (hot or [])[:5],
            }
        )
    return jsonify(
        {
            "ok": True,
            "month": cfg.get("month"),
            "thesis": cfg.get("thesis"),
            "mode": cfg.get("mode") or ("flat" if _flat() else "mainline"),
            "flat": _flat(),
            "mainline": _mainline_payload(),
            "market": market,
            "build": build,
            "rows": rows,
            "hot": hot,
        }
    )


def _collect_market() -> tuple[list[dict], list[dict], dict, dict]:
    """板块 + 自选信号 + 行情 + 大盘环境（同一次刷新内复用，避免三接口各拉一遍）。"""
    stocks = load_watchlist()
    active = [s for s in stocks if not s.get("disabled")]
    codes = [s["code"] for s in active]
    sector_rows, hot, cfg = build_sector_rows()
    stocks = annotate_stocks_for_mainline(stocks, sector_rows, flat=_flat())
    if _flat():
        tag_sector_ok(stocks, sector_rows)
    market = load_market_regime()
    state = load_state()
    held = list((state.get("positions") or {}).keys())
    all_codes = list(dict.fromkeys(codes + held))
    quotes = fetch_quotes(all_codes) if all_codes else {}
    signal_rows = build_signal_rows(stocks, quotes)
    # 挂到函数属性，供 /api/refresh 一次返回，少打东财
    _collect_market._last_extra = {"hot": hot, "cfg": cfg}  # type: ignore[attr-defined]
    return sector_rows, signal_rows, quotes, market


@app.get("/api/paper")
def api_paper():
    try:
        sector_rows, signal_rows, quotes, market = _collect_market()
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 502
    state = load_state()
    snap = portfolio_snapshot(
        state, quotes, sector_rows, signal_rows, market, flat=_flat()
    )
    if _want_summary():
        positions = snap.get("positions") or []
        if isinstance(positions, list):
            pos_brief = [
                {
                    "code": p.get("code"),
                    "name": p.get("name"),
                    "shares": p.get("shares"),
                    "cost": p.get("cost"),
                    "price": p.get("price"),
                    "pnl_pct": p.get("pnl_pct"),
                }
                for p in positions[:8]
            ]
        elif isinstance(positions, dict):
            pos_brief = {
                k: {
                    "shares": v.get("shares"),
                    "cost": v.get("cost"),
                    "name": v.get("name"),
                }
                for k, v in list(positions.items())[:8]
            }
        else:
            pos_brief = positions
        return jsonify(
            {
                "ok": True,
                "summary": True,
                "flat": _flat(),
                "market": _market_brief(market),
                "build": _build_brief(snap.get("build") if isinstance(snap.get("build"), dict) else None),
                "cash": snap.get("cash"),
                "initial_cash": snap.get("initial_cash"),
                "equity": snap.get("equity"),
                "pnl": snap.get("pnl"),
                "pnl_pct": snap.get("pnl_pct"),
                "enabled": snap.get("enabled"),
                "positions": pos_brief,
                "session": snap.get("session"),
            }
        )
    return jsonify({"ok": True, "market": market, "flat": _flat(), **snap})


@app.post("/api/paper/tick")
def api_paper_tick():
    try:
        sector_rows, signal_rows, quotes, market = _collect_market()
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 502
    state = load_state()
    result = execute_tick(
        state,
        sector_rows=sector_rows,
        signal_rows=signal_rows,
        quotes=quotes,
        market=market,
        flat=_flat(),
    )
    snap = portfolio_snapshot(
        result["state"], quotes, sector_rows, signal_rows, market, flat=_flat()
    )
    return jsonify(
        {
            "ok": True,
            "actions": result.get("actions") or [],
            "build": result.get("build"),
            "market": market,
            "flat": _flat(),
            **snap,
        }
    )


@app.post("/api/refresh")
def api_refresh():
    """页面一键刷新：只采集行情一次，再撮合，避免 sectors+signals+tick 三打东财。"""
    try:
        sector_rows, signal_rows, quotes, market = _collect_market()
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 502
    extra = getattr(_collect_market, "_last_extra", {}) or {}
    cfg = extra.get("cfg") or load_sectors_config()
    hot = extra.get("hot") or []
    build = _assess_build(sector_rows, market)

    for r in signal_rows:
        sig = r.get("signal") or {}
        buy = sig.get("action") == "可买"
        r["can_open"] = bool(build.get("allow") and buy)
        if buy and not build.get("allow"):
            r["open_note"] = f"有买点但不可建仓：{build.get('reason')}"
        elif r["can_open"]:
            r["open_note"] = "扁平：强势股可买（观察确认后撮合；不看大盘）"
        else:
            r["open_note"] = ""

    state = load_state()
    result = execute_tick(
        state,
        sector_rows=sector_rows,
        signal_rows=signal_rows,
        quotes=quotes,
        market=market,
        flat=_flat(),
    )
    snap = portfolio_snapshot(
        result["state"], quotes, sector_rows, signal_rows, market, flat=_flat()
    )
    return jsonify(
        {
            "ok": True,
            "flat": _flat(),
            "market": market,
            "build": build,
            "sectors": {
                "month": cfg.get("month"),
                "thesis": cfg.get("thesis"),
                "mode": cfg.get("mode") or ("flat" if _flat() else "mainline"),
                "rows": sector_rows,
                "hot": hot,
            },
            "signals": {"rows": signal_rows},
            "paper": {
                "actions": result.get("actions") or [],
                "build": result.get("build") or build,
                "market": market,
                **snap,
            },
            "mainline": _mainline_payload(),
        }
    )


@app.post("/api/paper/toggle")
def api_paper_toggle():
    body = request.get_json(force=True) or {}
    state = load_state()
    if "enabled" in body:
        state["enabled"] = bool(body["enabled"])
    else:
        state["enabled"] = not bool(state.get("enabled", True))
    save_state(state)
    return jsonify({"ok": True, "enabled": state["enabled"]})


@app.post("/api/paper/reset")
def api_paper_reset():
    """重置空仓；可选 body.initial_cash 自定义本金（默认 20 万）。"""
    body = request.get_json(silent=True) or {}
    raw = body.get("initial_cash", body.get("cash"))
    cash = normalize_initial_cash(raw if raw is not None else INITIAL_CASH)
    st = reset_state(initial_cash=cash)
    return jsonify({"ok": True, "initial_cash": st["initial_cash"], "cash": st["cash"]})


if __name__ == "__main__":
    print("自选买入点助手 → http://127.0.0.1:8765")
    app.run(host="127.0.0.1", port=8765, debug=False)
