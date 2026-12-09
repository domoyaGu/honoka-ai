# T+1 模拟盘：扁平现行不看大盘门禁；强势个股（A/B + 多指标 + 观察）可直接买
# 大盘只软调仓位；主线模式仍走建仓窗
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from build_window import assess_build_window

ROOT = Path(__file__).resolve().parent
STATE_PATH = ROOT / "paper_state.json"

INITIAL_CASH = 200_000.0
# 用户自定义本金上下限（元）
MIN_INITIAL_CASH = 1_000.0
MAX_INITIAL_CASH = 100_000_000.0
MAX_POSITIONS = 3
# 单票目标仓位 = 1/最大持股数（略留手续费余地）；最多3只 → 约33%
POS_PCT_BUFFER = 0.98
LOT = 100
FEE_RATE = 0.00025  # 单边近似佣金
# 自动买入分数门槛；亏损后同票冷却（不再限制「单日新开只数 / 当日亏损后禁买」）
MAX_NEW_ENTRIES_PER_DAY = 0  # 0=不限制当日新开只数
MIN_BUY_SCORE = 75
LOSS_COOLDOWN_DAYS = 5
# 当日亏损卖出后是否禁止再开新仓：关闭，满足条件即可继续买
BLOCK_NEW_BUY_AFTER_LOSS_SAME_DAY = False
# 扁平 v7：不求主线、不看大盘门；多观察 + 多指标再买 + 时间止损
RS_TOP_PCT = 0.20
FLAT_MIN_PCT = 3.5
FLAT_MAX_PCT = 6.0  # 不追加速末端（略收紧）
FLAT_MIN_PRICE = 3.0
FLAT_RISK_PCT = 0.01
FLAT_MAX_POS_PCT = 0.22
FLAT_MIN_BUY_SCORE = 82  # 抬高：弱信号多观察也不进候选
FLAT_LOSS_STREAK_PAUSE = 3
FLAT_LOSS_STREAK_COOLDOWN_DAYS = 8
FLAT_PREV_MIN_PCT = 0.8
FLAT_VOL_RATIO = 1.2  # 放量确认略严
FLAT_COST_STOP = 0.025
FLAT_BE_AT = 0.04
FLAT_LOCK_AT = 0.07
FLAT_TRAIL_AT = 0.12
FLAT_TRAIL_GIVEBACK = 0.06  # 从峰值回吐 6%
FLAT_TIME_STOP_DAYS = 3  # 持有满 N 日仍未赚够则走
FLAT_TIME_STOP_MIN_MTM = 0.015
FLAT_MAX_BUYS_PER_OFFENSE = 3
FLAT_MAX_GAP_PCT = 2.5  # 高开过大多为陷阱
FLAT_MIN_BREADTH = 0.55  # 自选红盘占比
FLAT_MIN_AMOUNT_YI = 1.0  # 成交额门槛（亿）
FLAT_OFF_HIGH_MAX = 2.2  # 距今高过远不算干净买点
# True：允许补仓；触发看「每只票自己的线」，不是统一浮亏%
FLAT_ALLOW_TOP_UP = True
# 个股线补仓：打到支撑附近并站回才补；每票限次；每次只补缺口一部分
DIP_TOP_UP_MAX_TIMES = 2
DIP_TOP_UP_CHUNK = 0.45
DIP_TOUCH_TOL = 0.008  # 最低价打到线上方 0.8% 内算「触及」
DIP_RECLAIM_TOL = 0.002  # 现价站回线（允许极小误差）
DIP_STOP_BUFFER = 0.012  # 必须高于止损约 1.2%，贴止损不补
DIP_MIN_PULLBACK_FROM_PEAK = 0.01  # 相对持仓峰值至少回撤 1%，防横盘乱补
# 开仓观察：有信号先盯着，多看几轮再买（防一有信号就追高）
BUY_CONFIRM_TICKS = 4  # 至少累计看到可买次数
BUY_CONFIRM_MINUTES = 8  # 距首次信号已过分钟（与 ticks 取「且」）
BUY_CHASE_MAX_PCT = 0.008  # 相对首次信号价再涨超过约 0.8% 且仍贴观察期高点 → 继续等回
BUY_PULLBACK_OK_PCT = 0.004  # 相对观察期峰值回落 ≥0.4% 更放心买


def _target_pos_pct() -> float:
    n = max(1, int(MAX_POSITIONS))
    return (1.0 / n) * POS_PCT_BUFFER


def _now() -> datetime:
    return datetime.now()


def _today() -> str:
    return _now().strftime("%Y-%m-%d")


def _ts() -> str:
    return _now().strftime("%Y-%m-%d %H:%M:%S")


def is_trading_session(now: datetime | None = None) -> tuple[bool, str]:
    """
    A股连续竞价可交易时段（简化，不含集合竞价下单细节）：
    周一至周五 09:30–11:30、13:00–14:57。
    14:57 起进入收盘集合竞价，模拟盘不再新开买卖/加仓。
    """
    now = now or _now()
    if now.weekday() >= 5:
        return False, "周末休市，不撮合"
    hm = now.hour * 100 + now.minute
    if 930 <= hm < 1130:
        return True, "上午连续竞价"
    if 1300 <= hm < 1457:
        return True, "下午连续竞价"
    if 1457 <= hm <= 1500:
        return False, "已到14:57收盘集合竞价，停止模拟买卖"
    if hm > 1500:
        return False, "已收盘，停止模拟买卖"
    if hm < 930:
        return False, "未开盘，不撮合"
    return False, "午休/非交易时段，不撮合"


def normalize_initial_cash(value: Any, fallback: float = INITIAL_CASH) -> float:
    """解析用户本金；非法则回退 fallback。"""
    try:
        cash = float(value)
    except (TypeError, ValueError):
        cash = float(fallback)
    if not (cash == cash) or cash <= 0:  # NaN / non-positive
        cash = float(fallback)
    cash = max(MIN_INITIAL_CASH, min(MAX_INITIAL_CASH, cash))
    return round(cash, 2)


def default_state(initial_cash: float | None = None) -> dict[str, Any]:
    cash = normalize_initial_cash(
        initial_cash if initial_cash is not None else INITIAL_CASH
    )
    return {
        "cash": cash,
        "initial_cash": cash,
        "positions": {},  # code -> pos
        "trades": [],
        "events": [],
        "enabled": True,
        "updated": _ts(),
        # code -> 禁止再买入至该日（含），用于止损后冷却
        "reentry_block": {},
        # 若为某交易日，则该日禁止新建仓（当日刚亏损卖出）
        "block_new_buy_date": None,
        "loss_streak": 0,
        "flat_pause_until": None,
        # 当前进攻波已新开笔数；大盘离开进攻时清零
        "flat_offense_buys": 0,
        "flat_offense_active": False,
        # code -> {first_ts, first_price, peak_price, hits} 开仓观察池
        "watch": {},
    }


def load_state() -> dict[str, Any]:
    if not STATE_PATH.exists():
        st = default_state()
        save_state(st)
        return st
    return json.loads(STATE_PATH.read_text(encoding="utf-8"))


def save_state(state: dict[str, Any]) -> None:
    state["updated"] = _ts()
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def reset_state(initial_cash: float | None = None) -> dict[str, Any]:
    st = default_state(initial_cash=initial_cash)
    save_state(st)
    return st


def evaluate_exit(quote: dict[str, Any], pos: dict[str, Any]) -> dict[str, Any] | None:
    """持仓卖出信号。返回 None 表示无卖点。"""
    price = quote["price"]
    open_ = quote["open"]
    avg = quote.get("avg")
    method = pos.get("method") or ""
    cost = float(pos.get("cost") or 0)

    # ---------- 扁平 v5：成本止损 + 抬止损 + 峰值回吐 + 时间止损 ----------
    if pos.get("flat_entry") and cost > 0:
        mtm = (price - cost) / cost
        peak = max(float(pos.get("peak_price") or price), price)
        pos["peak_price"] = peak
        base_stop = cost * (1.0 - FLAT_COST_STOP)
        if mtm >= FLAT_TRAIL_AT:
            want = peak * (1.0 - FLAT_TRAIL_GIVEBACK)
        elif mtm >= FLAT_LOCK_AT:
            want = cost * 1.02
        elif mtm >= FLAT_BE_AT:
            want = cost
        else:
            want = base_stop
        cur = float(pos.get("stop") or 0) or base_stop
        new_stop = round(max(cur, want, base_stop), 3)
        pos["stop"] = new_stop
        if price < new_stop * 0.999:
            return {
                "action": "可卖",
                "reason": f"扁平止损/移动止损 {new_stop}（成本{cost} 浮盈{mtm*100:.1f}%）",
                "score": 90,
            }
        # 时间止损：拿了几天还不跟，多半是假突破
        buy_date = pos.get("buy_date") or ""
        if buy_date and buy_date < _today():
            try:
                from datetime import datetime as _dt

                held = (_dt.strptime(_today(), "%Y-%m-%d") - _dt.strptime(buy_date, "%Y-%m-%d")).days
            except Exception:
                held = 0
            if held >= FLAT_TIME_STOP_DAYS and mtm < FLAT_TIME_STOP_MIN_MTM:
                return {
                    "action": "可卖",
                    "reason": f"时间止损：持有{held}日未跟出（浮盈{mtm*100:.1f}%）",
                    "score": 78,
                }
        if mtm <= -0.05:
            return {
                "action": "可卖",
                "reason": f"浮亏超5%（成本{cost}）",
                "score": 75,
            }
        return None

    stop = pos.get("stop")
    if stop and price < stop * 0.999:
        return {
            "action": "可卖",
            "reason": f"跌破买入止损/失效位 {stop}",
            "score": 90,
        }

    # B类：破开盘且破均价 → 结构坏
    if str(method).startswith("B") or method in ("突破",):
        if price < open_ * 0.998 and (avg is None or price < avg * 0.997):
            return {
                "action": "可卖",
                "reason": f"买法{method}结构破坏：破开盘{open_}" + (f"且破均价{avg}" if avg else ""),
                "score": 85,
            }

    # A类：破 reclaim（stop 已覆盖）；再破开盘加强
    if method == "A" and price < open_ * 0.995 and (avg is None or price < avg):
        return {
            "action": "可卖",
            "reason": f"买法A走坏：破开盘且弱于均价",
            "score": 80,
        }

    if cost > 0 and (price - cost) / cost <= -0.05:
        return {
            "action": "可卖",
            "reason": f"浮亏超5%（成本{cost}）",
            "score": 75,
        }

    return None


def _lot_shares(cash_budget: float, price: float) -> int:
    if price <= 0 or cash_budget < price * LOT:
        return 0
    shares = int(cash_budget // (price * LOT)) * LOT
    return shares


def _fee(amount: float) -> float:
    return round(amount * FEE_RATE, 2)


def _append_event(state: dict, text: str) -> None:
    state.setdefault("events", []).insert(0, {"time": _ts(), "text": text})
    state["events"] = state["events"][:80]


def _append_event_once(state: dict, key: str, text: str) -> None:
    if state.get("_last_note_key") == key:
        return
    state["_last_note_key"] = key
    _append_event(state, text)


def _register_loss_cooldown(state: dict, code: str) -> None:
    """亏损卖出后冷却若干自然日，避免同票反复打脸。"""
    from datetime import timedelta

    until = (_now() + timedelta(days=LOSS_COOLDOWN_DAYS)).strftime("%Y-%m-%d")
    blocks = state.setdefault("reentry_block", {})
    prev = blocks.get(code)
    if not prev or until > prev:
        blocks[code] = until
    _append_event(state, f"亏损冷却 {code} 至 {until}（含）")


def _is_reentry_blocked(state: dict, code: str) -> bool:
    blocks = state.get("reentry_block") or {}
    until = blocks.get(code)
    if not until:
        return False
    if _today() <= until:
        return True
    # 过期清理
    blocks.pop(code, None)
    return False


def _equity(state: dict, quotes: dict[str, dict]) -> float:
    total = float(state.get("cash") or 0)
    for code, pos in (state.get("positions") or {}).items():
        q = quotes.get(code)
        px = q["price"] if q else float(pos.get("cost") or 0)
        total += px * int(pos.get("shares") or 0)
    return round(total, 2)


def mark_positions(state: dict, quotes: dict[str, dict], watch_by_code: dict[str, dict]) -> list[dict]:
    """刷新持仓市值与卖出信号（不成交）。"""
    rows = []
    for code, pos in list((state.get("positions") or {}).items()):
        q = quotes.get(code)
        cost = float(pos.get("cost") or 0)
        shares = int(pos.get("shares") or 0)
        if pos.get("cost_amount") is None:
            pos["cost_amount"] = round(shares * cost, 2)
        if not q or not q.get("price"):
            buy_date = pos.get("buy_date") or ""
            rows.append(
                {
                    "code": code,
                    "pos": pos,
                    "quote": None,
                    "exit": None,
                    "sellable": bool(buy_date and buy_date < _today()),
                }
            )
            continue
        exit_sig = evaluate_exit(q, pos)
        buy_date = pos.get("buy_date") or ""
        sellable = bool(buy_date and buy_date < _today())
        mtm = round((q["price"] - cost) / cost * 100, 2) if cost else 0
        market_value = round(shares * float(q["price"]), 2)
        pos["last_price"] = q["price"]
        pos["mtm_pct"] = mtm
        pos["market_value"] = market_value
        pos["name"] = q.get("name") or pos.get("name") or code
        # 刷新持仓峰值，供「相对峰值回撤」补仓判断
        peak = float(pos.get("peak_price") or cost or q["price"])
        pos["peak_price"] = max(peak, float(q["price"]))
        rows.append(
            {
                "code": code,
                "pos": pos,
                "quote": q,
                "exit": exit_sig,
                "sellable": sellable,
                "watch": watch_by_code.get(code),
            }
        )
    return rows


def execute_tick(
    state: dict[str, Any],
    *,
    sector_rows: list[dict],
    signal_rows: list[dict],
    quotes: dict[str, dict],
    market: dict | None = None,
    flat: bool = False,
) -> dict[str, Any]:
    """一次模拟撮合：先卖后买。仅连续竞价时段成交。flat=无视板块主线。"""
    build = assess_build_window(sector_rows, market, flat=flat)
    market = market or build.get("market") or {}
    # 扁平：按自然日计新开笔数（不再绑「进攻波」——已不看大盘门）
    if flat:
        day = _today()
        if state.get("flat_offense_day") != day:
            state["flat_offense_day"] = day
            state["flat_offense_buys"] = 0
        state["flat_offense_active"] = True
    watch_by_code = {r["stock"]["code"]: r["stock"] for r in signal_rows if r.get("stock")}
    pos_rows = mark_positions(state, quotes, watch_by_code)

    if not state.get("enabled", True):
        return {
            "state": state,
            "build": build,
            "actions": [],
            "note": "模拟盘已暂停",
            "session": {"open": False, "text": "已暂停"},
        }

    session_ok, session_text = is_trading_session()
    if not session_ok:
        # 仍刷新持仓市值，但不买卖、不加仓
        save_state(state)
        return {
            "state": state,
            "build": build,
            "actions": [],
            "note": session_text,
            "session": {"open": False, "text": session_text},
            "equity": _equity(state, quotes),
        }

    actions: list[dict] = []

    # ---- 卖出 ----
    for row in pos_rows:
        exit_sig = row.get("exit")
        if not exit_sig or exit_sig.get("action") != "可卖":
            continue
        code = row["code"]
        pos = state["positions"].get(code)
        q = row.get("quote")
        if not pos or not q:
            continue
        if not row.get("sellable"):
            actions.append(
                {
                    "type": "卖出锁定",
                    "code": code,
                    "name": pos.get("name") or code,
                    "reason": f"T+1未到（买入日{pos.get('buy_date')}），信号：{exit_sig['reason']}",
                }
            )
            lock_key = f"t1:{code}:{_today()}:{exit_sig['reason'][:20]}"
            if state.get("_last_t1_key") != lock_key:
                _append_event(state, f"T+1锁定 {pos.get('name') or code}：{exit_sig['reason']}")
                state["_last_t1_key"] = lock_key
            continue

        shares = int(pos["shares"])
        price = float(q["price"])
        amount = round(shares * price, 2)
        fee = _fee(amount)
        # 印花税近似
        stamp = round(amount * 0.0005, 2)
        net = round(amount - fee - stamp, 2)
        cost_amt = round(shares * float(pos["cost"]), 2)
        pnl = round(net - cost_amt, 2)
        state["cash"] = round(float(state["cash"]) + net, 2)
        trade = {
            "side": "sell",
            "code": code,
            "name": pos.get("name") or code,
            "shares": shares,
            "price": price,
            "amount": amount,
            "fee": round(fee + stamp, 2),
            "pnl": pnl,
            "reason": exit_sig["reason"],
            "time": _ts(),
            "date": _today(),
        }
        state.setdefault("trades", []).insert(0, trade)
        del state["positions"][code]
        actions.append({"type": "卖出", **trade})
        _append_event(state, f"卖出 {trade['name']} {shares}股 @{price} 盈亏{pnl:+.2f}｜{exit_sig['reason']}")
        if pnl < 0:
            _register_loss_cooldown(state, code)
            if BLOCK_NEW_BUY_AFTER_LOSS_SAME_DAY:
                state["block_new_buy_date"] = _today()
            streak = int(state.get("loss_streak") or 0) + 1
            state["loss_streak"] = streak
            if flat and streak >= FLAT_LOSS_STREAK_PAUSE:
                from datetime import timedelta

                until = (_now() + timedelta(days=FLAT_LOSS_STREAK_COOLDOWN_DAYS)).strftime("%Y-%m-%d")
                state["flat_pause_until"] = until
                _append_event(state, f"扁平模式：连续亏损{streak}笔，暂停新建至{until}")
        else:
            state["loss_streak"] = 0

    # ---- 加仓：仅「跌够了」才补，禁止刚开仓按目标仓位追高补满 ----
    if build["allow"] and (not flat or FLAT_ALLOW_TOP_UP):
        actions.extend(
            _dip_top_up_positions(
                state,
                quotes=quotes,
                pos_rows=pos_rows,
                signal_rows=signal_rows,
                build=build,
                flat=flat,
            )
        )
    elif not build["allow"]:
        _maybe_note_blocked(state, build, signal_rows)
        # 大盘/主线禁止时：不新建、不加仓
        save_state(state)
        return {
            "state": state,
            "build": build,
            "actions": actions,
            "equity": _equity(state, quotes),
            "session": {"open": True, "text": session_text},
            "note": session_text,
        }

    # ---- 新建仓：必须 建仓窗口 + 个股可买，且未满最大持股数 ----
    today = _today()
    pause_until = state.get("flat_pause_until")
    if flat and pause_until and today <= pause_until:
        _append_event_once(
            state,
            f"flatpause:{today}",
            f"扁平模式连亏暂停中（至{pause_until}）",
        )
        save_state(state)
        return {
            "state": state,
            "build": build,
            "actions": actions,
            "equity": _equity(state, quotes),
            "session": {"open": True, "text": session_text},
            "note": f"扁平连亏暂停至{pause_until}",
        }
    if BLOCK_NEW_BUY_AFTER_LOSS_SAME_DAY and state.get("block_new_buy_date") == today:
        _append_event_once(
            state,
            f"blockbuy:{today}",
            f"当日已有亏损卖出，禁止轮动开新仓（防假脉冲连打）",
        )
        save_state(state)
        return {
            "state": state,
            "build": build,
            "actions": actions,
            "equity": _equity(state, quotes),
            "session": {"open": True, "text": session_text},
            "note": "当日亏损卖出后禁止新建仓",
        }

    min_score = FLAT_MIN_BUY_SCORE if flat else MIN_BUY_SCORE
    # 清理：已不在可买列表的观察票拿掉
    buyable_now = {
        r["stock"]["code"]
        for r in signal_rows
        if r.get("stock")
        and (r.get("signal") or {}).get("action") == "可买"
        and float((r.get("signal") or {}).get("score") or 0) >= min_score
    }
    watch = state.setdefault("watch", {})
    for code in list(watch.keys()):
        if code not in buyable_now:
            watch.pop(code, None)

    candidates = []
    for r in signal_rows:
        sig = r.get("signal") or {}
        stock = r.get("stock") or {}
        q = r.get("quote")
        if stock.get("disabled") or not q:
            continue
        if sig.get("action") != "可买":
            continue
        if float(sig.get("score") or 0) < min_score:
            continue
        if flat and not _flat_stock_indicators_ok(stock, q, sig):
            continue
        code = stock["code"]
        if code in state.get("positions", {}):
            continue
        if _is_reentry_blocked(state, code):
            continue
        # 观察确认：先记入 watch，满足次数+时间且未继续猛追高才进入候选
        if not _watch_confirm_ready(state, code, q):
            continue
        candidates.append(r)

    # 扁平：当日相对强势 + 昨日相对强势（双日 RS）
    if flat and candidates and quotes:
        pcts = sorted(
            float(q.get("pct") or 0)
            for q in quotes.values()
            if q and q.get("price")
        )
        prev_pcts = sorted(
            float(q.get("prev_pct") or -999)
            for q in quotes.values()
            if q and q.get("price") and q.get("prev_pct") is not None
        )
        rs_cut = pcts[max(0, int(len(pcts) * (1.0 - RS_TOP_PCT)) - 1)] if pcts else FLAT_MIN_PCT
        prev_cut = (
            prev_pcts[max(0, int(len(prev_pcts) * (1.0 - 0.40)) - 1)] if len(prev_pcts) >= 5 else None
        )
        before = len(candidates)

        def _ok_rs(r: dict) -> bool:
            qq = r.get("quote") or {}
            if float(qq.get("pct") or 0) < max(rs_cut, FLAT_MIN_PCT):
                return False
            if prev_cut is None or qq.get("prev_pct") is None:
                return True
            return float(qq.get("prev_pct") or -999) >= max(prev_cut, FLAT_PREV_MIN_PCT)

        candidates = [r for r in candidates if _ok_rs(r)]
        if before and not candidates:
            _append_event_once(
                state,
                f"rs:{_today()}",
                f"扁平：未同时满足今日RS前{int(RS_TOP_PCT*100)}%+昨日偏强",
            )

    if flat:
        candidates.sort(
            key=lambda r: (
                -float((r.get("quote") or {}).get("pct") or 0),
                -float(r["signal"].get("score") or 0),
                r["stock"]["code"],
            )
        )
    else:
        # 主线模式：主线成分优先，其次跟风，再按分数
        def _main_rank(r: dict) -> tuple:
            tags = (r.get("stock") or {}).get("tags") or []
            if "主线" in tags:
                pri = 0
            elif "主线跟风" in tags:
                pri = 1
            else:
                pri = 2
            return (pri, -float((r.get("signal") or {}).get("score") or 0), r["stock"]["code"])

        candidates.sort(key=_main_rank)

    new_entries = 0
    for r in candidates:
        if len(state.get("positions") or {}) >= MAX_POSITIONS:
            break
        if MAX_NEW_ENTRIES_PER_DAY > 0 and new_entries >= MAX_NEW_ENTRIES_PER_DAY:
            break
        if flat and int(state.get("flat_offense_buys") or 0) >= FLAT_MAX_BUYS_PER_OFFENSE:
            _append_event_once(
                state,
                f"offense:{_today()}",
                f"扁平：本段建仓窗已开满{FLAT_MAX_BUYS_PER_OFFENSE}笔，不再加新",
            )
            break
        stock = r["stock"]
        sig = r["signal"]
        q = r["quote"]
        code = stock["code"]
        tags = stock.get("tags") or []
        equity = _equity(state, quotes)
        max_pct = _target_pos_pct()
        # 空仓首开再打七折试仓，降低一日假窗口满仓伤害
        size_factor = float(build.get("size_factor") or 1.0)
        if not state.get("positions"):
            size_factor *= 0.7
        if flat:
            max_pct = min(max_pct, FLAT_MAX_POS_PCT)
        budget = equity * max_pct * size_factor
        budget = min(budget, float(state["cash"]) * POS_PCT_BUFFER)
        price = float(q["price"])
        if flat:
            stop = round(price * (1.0 - FLAT_COST_STOP), 3)
        else:
            stop = _stop_from_signal(sig, q)
        # 扁平：按止损距做风险仓位，避免低价票半仓一夜爆亏
        if flat and stop and price > stop:
            risk_ps = max(price - float(stop), price * 0.01)
            risk_budget = equity * FLAT_RISK_PCT
            shares_risk = _lot_shares(risk_budget / risk_ps * price, price)
            shares_cap = _lot_shares(budget, price)
            shares = min(shares_risk, shares_cap) if shares_risk and shares_cap else 0
        else:
            shares = _lot_shares(budget, price)
        if shares <= 0:
            continue
        amount = round(shares * price, 2)
        fee = _fee(amount)
        total = round(amount + fee, 2)
        if total > float(state["cash"]):
            shares = _lot_shares(float(state["cash"]) - 1, price)
            if shares <= 0:
                continue
            amount = round(shares * price, 2)
            fee = _fee(amount)
            total = round(amount + fee, 2)
        state["cash"] = round(float(state["cash"]) - total, 2)
        state.get("watch", {}).pop(code, None)
        pos = {
            "name": q.get("name") or stock.get("name") or code,
            "shares": shares,
            "cost": price,
            "cost_amount": amount,
            "buy_fee": fee,
            "buy_date": _today(),
            "buy_time": _ts(),
            "method": sig.get("method"),
            "stop": stop,
            "entry_title": sig.get("title"),
            "entry_reason": sig.get("reason"),
            "build_mode": build.get("mode"),
            "tags": tags,
            "flat_entry": bool(flat),
            "peak_price": price,
            "dip_top_ups": 0,
            "entry_open": float(q.get("open") or price),
            "entry_avg": float(q["avg"]) if q.get("avg") is not None else None,
        }
        state.setdefault("positions", {})[code] = pos
        trade = {
            "side": "buy",
            "code": code,
            "name": pos["name"],
            "shares": shares,
            "price": price,
            "amount": amount,
            "fee": fee,
            "reason": f"[{build['mode']}] {sig.get('title')}｜{sig.get('reason')}",
            "time": _ts(),
            "date": _today(),
            "stop": stop,
        }
        state.setdefault("trades", []).insert(0, trade)
        actions.append({"type": "买入", **trade})
        new_entries += 1
        if flat:
            state["flat_offense_buys"] = int(state.get("flat_offense_buys") or 0) + 1
        _append_event(
            state,
            f"买入 {pos['name']} {shares}股 @{price} 总价{amount:.2f} 止损{stop}｜建仓:{build['mode']}｜买入:{sig.get('method')}",
        )

    save_state(state)
    return {
        "state": state,
        "build": build,
        "actions": actions,
        "equity": _equity(state, quotes),
        "session": {"open": True, "text": session_text},
        "note": session_text,
    }


def _flat_stock_indicators_ok(stock: dict, quote: dict, sig: dict) -> bool:
    """
    扁平个股侧多指标：涨幅区间、放量、昨强、板块延续、双均、高开、距今高、买法质量。
    任一项不干净 → 不进候选（可继续观察池外信号）。
    """
    px = float(quote.get("price") or 0)
    pct = float(quote.get("pct") or 0)
    if px < FLAT_MIN_PRICE or pct < FLAT_MIN_PCT or pct > FLAT_MAX_PCT:
        return False
    if float(quote.get("amount_yi") or 0) < FLAT_MIN_AMOUNT_YI:
        return False
    prev_pct = quote.get("prev_pct")
    if prev_pct is not None and float(prev_pct) < FLAT_PREV_MIN_PCT:
        return False
    avg5 = quote.get("amount_yi_avg5")
    if avg5 is not None and float(avg5) > 0:
        if float(quote.get("amount_yi") or 0) < float(avg5) * FLAT_VOL_RATIO:
            return False
    if stock.get("sector_ok") is False:
        return False
    # 板块延续：昨弱且不暖 → 跳过
    if stock.get("sector_ok_prev") is False and stock.get("sector_warm_prev") is not True:
        return False
    if quote.get("above_ma5") is False:
        return False
    if quote.get("above_ma10") is False and quote.get("ma10") is not None:
        return False
    gap = quote.get("gap_pct")
    if gap is not None and float(gap) > FLAT_MAX_GAP_PCT:
        return False
    # 距今高：仍贴加速末端则不买（与 signal 硬排除互补）
    high = float(quote.get("high") or 0)
    pre = float(quote.get("preclose") or 0)
    if high > 0 and pre > 0 and px > 0:
        off_high = (high - px) / pre * 100
        if off_high < 0.35 and pct >= 5.5:
            return False
        if off_high > FLAT_OFF_HIGH_MAX and pct < 4.0:
            # 回得太深、涨幅又不够 → 结构不干净
            return False
    # 须站稳开盘；有均价则也要站稳
    open_ = float(quote.get("open") or 0)
    if open_ > 0 and px < open_ * 0.997:
        return False
    avg = quote.get("avg")
    if avg is not None and px < float(avg) * 0.996:
        return False
    # 只认明确买法（突破分通常够不着自动门槛，仍可人工看）
    method = str(sig.get("method") or "")
    if method not in ("A", "B"):
        return False
    return True


def _watch_confirm_ready(state: dict, code: str, quote: dict) -> bool:
    """
    有可买信号先观察：hits + 时间都够，且没有继续猛追高（最好略回落），才允许开仓。
    返回 False = 本轮只观察、不买。
    """
    price = float(quote.get("price") or 0)
    if price <= 0:
        return False
    watch = state.setdefault("watch", {})
    now = _ts()
    w = watch.get(code)
    if not w:
        watch[code] = {
            "first_ts": now,
            "first_price": price,
            "peak_price": price,
            "hits": 1,
            "date": _today(),
        }
        _append_event_once(
            state,
            f"watch:{code}:{_today()}",
            f"观察 {quote.get('name') or code}：首次可买 @{price}，多看几轮再决定",
        )
        return False

    w["hits"] = int(w.get("hits") or 0) + 1
    w["peak_price"] = max(float(w.get("peak_price") or price), price)
    first_price = float(w.get("first_price") or price)
    peak = float(w.get("peak_price") or price)
    hits = int(w.get("hits") or 0)

    try:
        t0 = datetime.strptime(str(w.get("first_ts") or now), "%Y-%m-%d %H:%M:%S")
        elapsed_min = (datetime.now() - t0).total_seconds() / 60.0
    except Exception:
        elapsed_min = 0.0

    if hits < BUY_CONFIRM_TICKS or elapsed_min < BUY_CONFIRM_MINUTES:
        if hits in (2, BUY_CONFIRM_TICKS - 1) or int(elapsed_min) in (3, 5):
            _append_event_once(
                state,
                f"watchprog:{code}:{_today()}:{hits}",
                f"观察 {quote.get('name') or code}：第{hits}次可买，已盯{elapsed_min:.0f}分钟（需≥{BUY_CONFIRM_TICKS}次/{BUY_CONFIRM_MINUTES}分钟）",
            )
        return False

    # 仍贴观察期高点且相对首次信号继续抬升 → 追高，继续等
    chased = price >= first_price * (1.0 + BUY_CHASE_MAX_PCT) and price >= peak * 0.997
    if chased:
        _append_event_once(
            state,
            f"chase:{code}:{_today()}:{int(elapsed_min)}",
            f"观察 {quote.get('name') or code}：已够时次但仍在追高（现{price}/首{first_price}/峰{peak}），等回落再买",
        )
        return False

    # 相对峰值几乎没回落、又刚好卡在追高线边缘 → 再等一轮更稳
    if peak > 0 and (peak - price) / peak < BUY_PULLBACK_OK_PCT and price >= first_price * (1.0 + BUY_CHASE_MAX_PCT * 0.5):
        _append_event_once(
            state,
            f"holdpeak:{code}:{_today()}:{int(elapsed_min)}",
            f"观察 {quote.get('name') or code}：仍贴观察期高点，再等轻微回落",
        )
        return False
    return True


def _stock_dip_line(pos: dict, quote: dict) -> tuple[float | None, str]:
    """
    每只票自己的补仓参考线（不是统一浮亏%）：
    - 买法B：今日开盘/均价里更高的那条「站稳线」（无则用开仓时记录）
    - 买法A：收回线（止损/reclaim）
    - 其它：开盘线；且不得低于止损
    """
    method = str(pos.get("method") or "")
    stop = float(pos.get("stop") or 0) or None
    open_ = float(quote.get("open") or pos.get("entry_open") or 0) or None
    avg_raw = quote.get("avg")
    if avg_raw is None:
        avg_raw = pos.get("entry_avg")
    avg = float(avg_raw) if avg_raw is not None else None

    line: float | None = None
    name = ""
    if method.startswith("B"):
        cands = [x for x in (open_, avg) if x and x > 0]
        if cands:
            line = max(cands)
            name = "B站稳线(开盘/均价)"
    elif method == "A":
        line = stop or open_
        name = "A收回线"
    else:
        line = open_ or stop
        name = "开盘线"

    if line is None or line <= 0:
        return None, ""
    if stop and line <= stop:
        line = stop * (1.0 + DIP_STOP_BUFFER)
        name = "止损上方回流带"
    return round(line, 3), name


def _dip_top_up_positions(
    state: dict,
    *,
    quotes: dict[str, dict],
    pos_rows: list[dict],
    signal_rows: list[dict],
    build: dict,
    flat: bool = False,
) -> list[dict]:
    """按个股支撑线补仓：触及并站回才补；贴止损/有卖点不补。"""
    actions: list[dict] = []
    target_pct = _target_pos_pct() * float(build.get("size_factor") or 1.0)
    if flat:
        target_pct = min(target_pct, FLAT_MAX_POS_PCT)
    sig_by_code = {
        r["stock"]["code"]: r.get("signal") or {}
        for r in signal_rows
        if r.get("stock") and r.get("stock").get("code")
    }

    for row in pos_rows:
        code = row["code"]
        pos = state.get("positions", {}).get(code)
        q = row.get("quote") or quotes.get(code)
        if not pos or not q or not q.get("price"):
            continue
        if row.get("exit") and row["exit"].get("action") == "可卖":
            continue

        price = float(q["price"])
        low = float(q.get("low") or price)
        cost = float(pos.get("cost") or 0)
        stop = float(pos.get("stop") or 0) or None
        times = int(pos.get("dip_top_ups") or 0)
        if times >= DIP_TOP_UP_MAX_TIMES:
            continue
        if stop and price <= stop * (1.0 + DIP_STOP_BUFFER * 0.5):
            continue  # 贴止损不补

        line, line_name = _stock_dip_line(pos, q)
        if not line:
            continue

        # 必须先砸到该票自己的线附近，再站回
        touched = low <= line * (1.0 + DIP_TOUCH_TOL)
        reclaimed = price >= line * (1.0 - DIP_RECLAIM_TOL)
        if not (touched and reclaimed):
            continue

        # 相对持仓峰值有回撤，避免刚买横盘就补
        peak = float(pos.get("peak_price") or cost or price)
        if peak > 0 and (peak - price) / peak < DIP_MIN_PULLBACK_FROM_PEAK:
            continue

        # 结构仍破开盘且破均 → 不补
        open_ = float(q.get("open") or 0)
        avg = q.get("avg")
        if open_ > 0 and price < open_ * 0.998 and avg and price < float(avg) * 0.997:
            continue

        equity = _equity(state, quotes)
        if equity <= 0:
            break
        cur_shares = int(pos.get("shares") or 0)
        cur_mv = cur_shares * price
        cur_pct = cur_mv / equity
        if cur_pct >= target_pct * 0.92:
            continue

        need_value = (equity * target_pct - cur_mv) * DIP_TOP_UP_CHUNK
        budget = min(need_value, float(state["cash"]) * POS_PCT_BUFFER)
        add_shares = _lot_shares(budget, price)
        if add_shares <= 0:
            continue
        amount = round(add_shares * price, 2)
        fee = _fee(amount)
        total = round(amount + fee, 2)
        if total > float(state["cash"]):
            add_shares = _lot_shares(float(state["cash"]) - 1, price)
            if add_shares <= 0:
                continue
            amount = round(add_shares * price, 2)
            fee = _fee(amount)
            total = round(amount + fee, 2)

        old_shares = cur_shares
        old_cost = cost if cost > 0 else price
        new_shares = old_shares + add_shares
        new_cost = round((old_shares * old_cost + add_shares * price) / new_shares, 4)
        state["cash"] = round(float(state["cash"]) - total, 2)
        pos["shares"] = new_shares
        pos["cost"] = new_cost
        pos["cost_amount"] = round(
            float(pos.get("cost_amount") or (old_shares * old_cost)) + amount, 2
        )
        pos["buy_fee"] = round(float(pos.get("buy_fee") or 0) + fee, 2)
        pos["dip_top_ups"] = times + 1
        sig = sig_by_code.get(code) or {}
        if sig.get("levels"):
            pos["stop"] = _stop_from_signal(sig, q)

        mtm = (price / old_cost - 1) * 100 if old_cost else 0
        trade = {
            "side": "buy",
            "code": code,
            "name": pos.get("name") or code,
            "shares": add_shares,
            "price": price,
            "amount": amount,
            "fee": fee,
            "reason": (
                f"[个股线补仓] 触及并站回{line_name}{line}｜低{low} 现{price}｜"
                f"第{times+1}次+{add_shares}股｜浮亏{mtm:.1f}% 均价{new_cost}"
            ),
            "time": _ts(),
            "date": _today(),
            "stop": pos.get("stop"),
        }
        state.setdefault("trades", []).insert(0, trade)
        actions.append({"type": "个股线补仓", **trade})
        _append_event(
            state,
            f"个股线补仓 {pos.get('name') or code} +{add_shares}股 @{price} "
            f"线{line_name}{line} 均价{new_cost}",
        )
    return actions


def _top_up_positions(*args, **kwargs):
    """兼容旧名 → 跌后补仓。"""
    kwargs.setdefault("flat", True)
    return _dip_top_up_positions(*args, **kwargs)


def _stop_from_signal(sig: dict, quote: dict) -> float:
    levels = sig.get("levels") or {}
    method = sig.get("method") or ""
    if method == "A":
        return float(levels.get("reclaim") or quote.get("preclose") or quote["price"] * 0.98)
    if str(method).startswith("B"):
        open_ = float(levels.get("open") or quote["open"])
        avg = levels.get("avg") if levels.get("avg") is not None else quote.get("avg")
        if avg is not None:
            return round(min(open_, float(avg)), 3)
        return open_
    if method == "突破":
        bo = levels.get("breakout")
        if bo:
            return round(float(bo) * 0.99, 3)
    open_ = float(quote.get("open") or quote["price"])
    return round(open_ * 0.99, 3)


def _maybe_note_blocked(state: dict, build: dict, signal_rows: list[dict]) -> None:
    buys = [r for r in signal_rows if (r.get("signal") or {}).get("action") == "可买"]
    if not buys:
        return
    # 避免刷屏：同一分钟同类只记一次
    key = f"block:{_today()}:{build.get('mode')}:{len(buys)}"
    if state.get("_last_block_key") == key:
        return
    names = "、".join((r["stock"].get("name") or r["stock"]["code"]) for r in buys[:3])
    _append_event(state, f"有买入信号({names})但无建仓时机：{build.get('reason')}")
    state["_last_block_key"] = key


def portfolio_snapshot(
    state: dict,
    quotes: dict[str, dict],
    sector_rows: list[dict],
    signal_rows: list[dict],
    market: dict | None = None,
    flat: bool = False,
) -> dict:
    build = assess_build_window(sector_rows, market, flat=flat)
    watch_by_code = {r["stock"]["code"]: r["stock"] for r in signal_rows if r.get("stock")}
    positions = mark_positions(state, quotes, watch_by_code)
    equity = _equity(state, quotes)
    initial = float(state.get("initial_cash") or INITIAL_CASH)
    session_ok, session_text = is_trading_session()
    return {
        "cash": round(float(state.get("cash") or 0), 2),
        "initial_cash": round(initial, 2),
        "equity": equity,
        "pnl": round(equity - initial, 2),
        "pnl_pct": round((equity - initial) / initial * 100, 2) if initial else 0,
        "enabled": bool(state.get("enabled", True)),
        "updated": state.get("updated"),
        "build": build,
        "session": {"open": session_ok, "text": session_text},
        "note": session_text,
        "positions": positions,
        "trades": (state.get("trades") or [])[:30],
        "events": (state.get("events") or [])[:30],
    }
