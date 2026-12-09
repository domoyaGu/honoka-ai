# 全板块回测：默认今年初至今；可用 CLI 拉长到多年验证
# 输出每日决策（为何空仓/不买）+ 每笔成交明细 + 收益图
from __future__ import annotations

import argparse
import csv
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import requests

import paper_trade as pt
from eastmoney import HEADERS, _num, to_secid
from market_regime import assess_market_regime
from sector_engine import evaluate_sector, tag_sector_ok
from signal_engine import evaluate

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
CACHE = OUT / "kline_cache"

# 运行时由 configure() / CLI 覆盖
HIST_BEG = "20251201"
RANGE_BEG = "20260101"
RANGE_END = "20261111"
MONTH_BEG = "2026-01-01"
MONTH_END = "2026-11-11"
TAG = "202601_11"
WRITE_DAILY_MD = True
WRITE_FULL_JSON = True
PRINT_EVERY = 1
# True：按当日 live 强度轮动主线（长周期验证用，避免锁死在现行 PCB/CPO 叙事）
DYNAMIC_MAIN = False
# True：无视板块主线，全市场一视同仁（仅大盘仓位门 + 个股A/B + 相对强势）
FLAT_MODE = False

ROLE_RANK = {"主线": 0, "主线跟风": 1, "支线": 2, "观察": 3, "情绪": 4}


def _ymd_compact(s: str) -> str:
    return s.replace("-", "")[:8]


def _ymd_dash(s: str) -> str:
    s = s.replace("-", "")[:8]
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}"


def configure(
    *,
    beg: str,
    end: str,
    tag: str | None = None,
    hist_pad_days: int = 40,
    dynamic_main: bool = False,
    flat: bool = False,
) -> None:
    """设置回测区间。beg/end 支持 2012-01-01 或 20120101。"""
    global HIST_BEG, RANGE_BEG, RANGE_END, MONTH_BEG, MONTH_END, TAG
    global WRITE_DAILY_MD, WRITE_FULL_JSON, PRINT_EVERY, DYNAMIC_MAIN, FLAT_MODE
    RANGE_BEG = _ymd_compact(beg)
    RANGE_END = _ymd_compact(end)
    MONTH_BEG = _ymd_dash(beg)
    MONTH_END = _ymd_dash(end)
    pad = datetime.strptime(RANGE_BEG, "%Y%m%d") - timedelta(days=hist_pad_days)
    HIST_BEG = pad.strftime("%Y%m%d")
    DYNAMIC_MAIN = dynamic_main and not flat
    FLAT_MODE = flat
    if tag:
        TAG = tag
    elif flat:
        TAG = f"{RANGE_BEG[:6]}_{RANGE_END[:6]}_flat"
    elif dynamic_main:
        TAG = f"{RANGE_BEG[:6]}_{RANGE_END[:6]}_dyn"
    else:
        TAG = f"{RANGE_BEG[:6]}_{RANGE_END[:6]}"
    # 多年回测：日报 MD / 全量 JSON 太大，改成年报摘要
    span_years = int(RANGE_END[:4]) - int(RANGE_BEG[:4])
    WRITE_DAILY_MD = span_years < 2
    WRITE_FULL_JSON = span_years < 2
    PRINT_EVERY = 20 if span_years >= 2 else 1


def apply_dynamic_mainline(sector_rows: list[dict]) -> list[dict]:
    """
    长周期验证：情绪板保留「情绪」；其余按当日 live_score 轮动
    Top1→主线，Top2→主线（若与Top1分差≤8否则跟风），其后跟风/支线/观察。
    """
    emos = [r for r in sector_rows if (r.get("month_role") == "情绪") or ("情绪" in (r.get("name") or ""))]
    others = [r for r in sector_rows if r not in emos]
    others.sort(key=lambda r: -(r.get("live_score") or 0))
    for i, r in enumerate(others):
        if i == 0:
            r["month_role"] = "主线"
            r["role_note"] = "动态主线"
        elif i == 1 and (others[0].get("live_score") or 0) - (r.get("live_score") or 0) <= 8:
            r["month_role"] = "主线"
            r["role_note"] = "动态主线并列"
        elif i <= 3:
            r["month_role"] = "主线跟风"
            r["role_note"] = "动态跟风"
        elif i <= 5:
            r["month_role"] = "支线"
            r["role_note"] = "动态支线"
        else:
            r["month_role"] = "观察"
            r["role_note"] = "动态观察"
    for r in emos:
        r["month_role"] = "情绪"
    sector_rows.sort(key=lambda r: (ROLE_RANK.get(r.get("month_role"), 9), -(r.get("live_score") or 0)))
    return sector_rows


def refresh_stock_tags(stocks: list[dict], sector_rows: list[dict]) -> None:
    """按当日板块角色刷新个股 tags，供买法B主线加成。"""
    role_by_id = {r.get("id"): r.get("month_role") for r in sector_rows}
    name_by_id = {r.get("id"): r.get("name") for r in sector_rows}
    for s in stocks:
        boards = s.get("boards") or []
        best_role, best_name, best_rank = "观察", "", 9
        for bid in boards:
            role = role_by_id.get(bid) or "观察"
            rk = ROLE_RANK.get(role, 9)
            if rk < best_rank:
                best_rank = rk
                best_role = role
                best_name = name_by_id.get(bid) or bid
        s["tags"] = [best_role, best_name] if best_name else [best_role]
        s["priority"] = best_rank


_HTTP = requests.Session()
_HTTP.trust_env = False  # 避开坏代理；东财直连


def fetch_klines(secid: str, beg: str, end: str) -> list[dict]:
    url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
    params = {
        "secid": secid,
        "fields1": "f1,f2,f3,f4,f5,f6",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
        "klt": 101,
        "fqt": 1,
        "beg": beg,
        "end": end,
        # 0 / 大 lmt：按 beg~end 返回完整日K（2012→2026 约 3600 根）
        "lmt": 10000,
    }
    for attempt in range(3):
        try:
            resp = _HTTP.get(url, params=params, headers=HEADERS, timeout=12)
            resp.raise_for_status()
            lines = (resp.json().get("data") or {}).get("klines") or []
            out = []
            for line in lines:
                p = str(line).split(",")
                if len(p) < 11:
                    continue
                vol = _num(p[5])
                amount = _num(p[6])
                avg = round(amount / (vol * 100), 3) if vol > 0 and amount > 0 else None
                out.append(
                    {
                        "date": p[0],
                        "open": _num(p[1]),
                        "close": _num(p[2]),
                        "high": _num(p[3]),
                        "low": _num(p[4]),
                        "vol": vol,
                        "amount": amount,
                        "pct": _num(p[8]),
                        "avg": avg,
                    }
                )
            return out
        except Exception:
            time.sleep(0.35 * (attempt + 1))
    return []


def _fetch_index_sina(symbol: str, datalen: int = 1023) -> list[dict]:
    """新浪指数日K兜底（东财被代理/限流时）。"""
    url = "https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData"
    try:
        resp = _HTTP.get(
            url,
            params={"symbol": symbol, "scale": 240, "ma": "no", "datalen": datalen},
            headers=HEADERS,
            timeout=15,
        )
        resp.raise_for_status()
        rows = resp.json()
        out = []
        prev = None
        for r in rows or []:
            close = _num(r.get("close"))
            open_ = _num(r.get("open"))
            high = _num(r.get("high"))
            low = _num(r.get("low"))
            vol = _num(r.get("volume"))
            pct = None
            if prev and prev > 0 and close is not None:
                pct = round((close / prev - 1) * 100, 2)
            out.append(
                {
                    "date": str(r.get("day")),
                    "open": open_,
                    "close": close,
                    "high": high,
                    "low": low,
                    "vol": vol,
                    "amount": 0.0,
                    "pct": pct,
                    "avg": None,
                }
            )
            prev = close
        return out
    except Exception:
        return []


def load_index_klines(secid: str) -> list[dict]:
    """指数 K 线落盘，避免分年/重跑时重复拉空。"""
    CACHE.mkdir(parents=True, exist_ok=True)
    key = secid.replace(".", "_")
    path = CACHE / f"idx_{key}_{HIST_BEG}_{RANGE_END}.json"
    if path.exists():
        try:
            bars = json.loads(path.read_text(encoding="utf-8"))
            if bars:
                return bars
        except Exception:
            pass
    bars = fetch_klines(secid, HIST_BEG, RANGE_END)
    if not bars:
        sina_map = {
            "1.000001": "sh000001",
            "0.399001": "sz399001",
            "0.399006": "sz399006",
        }
        sym = sina_map.get(secid)
        if sym:
            bars = _fetch_index_sina(sym, datalen=1200)
            # 裁到 hist~end（新浪按根数回溯）
            if bars:
                beg_d = f"{HIST_BEG[:4]}-{HIST_BEG[4:6]}-{HIST_BEG[6:8]}"
                end_d = f"{RANGE_END[:4]}-{RANGE_END[4:6]}-{RANGE_END[6:8]}"
                bars = [b for b in bars if beg_d <= b["date"] <= end_d]
    if bars:
        path.write_text(json.dumps(bars, ensure_ascii=False), encoding="utf-8")
    return bars


def fetch_board_members(board: str) -> list[dict]:
    url = "https://push2.eastmoney.com/api/qt/clist/get"
    out: list[dict] = []
    pn = 1
    while pn <= 30:
        params = {
            "pn": pn,
            "pz": 100,
            "po": 1,
            "np": 1,
            "fltt": 2,
            "invt": 2,
            "fid": "f12",
            "fs": f"b:{board}",
            "fields": "f12,f14",
        }
        resp = _HTTP.get(url, params=params, headers=HEADERS, timeout=12)
        resp.raise_for_status()
        data = resp.json().get("data") or {}
        rows = data.get("diff") or []
        if not rows:
            break
        for row in rows:
            code = str(row.get("f12") or "")
            name = row.get("f14") or code
            if code:
                out.append({"code": code, "name": name})
        total = int(data.get("total") or 0)
        if pn * 100 >= total:
            break
        pn += 1
        time.sleep(0.04)
    return out


def load_sectors() -> list[dict]:
    cfg = json.loads((ROOT / "sectors.json").read_text(encoding="utf-8"))
    return [s for s in cfg.get("sectors") or [] if s.get("board")]


def build_universe(sectors: list[dict]) -> list[dict]:
    by_code: dict[str, dict] = {}
    for s in sectors:
        role = s.get("month_role") or "观察"
        members = fetch_board_members(s["board"])
        print(f"board {s['name']} {s['board']} members={len(members)}")
        for m in members:
            code, name = m["code"], m["name"]
            if "ST" in name.upper() and name.upper().startswith(("*ST", "ST")):
                continue
            cur = by_code.get(code)
            tags = [role, s["name"]]
            if not cur:
                by_code[code] = {
                    "code": code,
                    "name": name,
                    "tags": tags,
                    "boards": [s["id"]],
                    "priority": ROLE_RANK.get(role, 9),
                }
            else:
                old_role = (cur.get("tags") or ["观察"])[0]
                if ROLE_RANK.get(role, 9) < ROLE_RANK.get(old_role, 9):
                    cur["tags"] = tags
                    cur["priority"] = ROLE_RANK.get(role, 9)
                cur.setdefault("boards", []).append(s["id"])
    stocks = list(by_code.values())
    stocks.sort(key=lambda x: (x.get("priority", 9), x["code"]))
    return stocks


def bars_to_map(bars: list[dict]) -> dict[str, dict]:
    return {b["date"]: b for b in bars}


def quote_from_bar(
    code: str,
    name: str,
    bar: dict,
    prev: dict | None,
    *,
    hist: list[dict] | None = None,
) -> dict:
    pre = prev["close"] if prev else bar["open"]
    amount_yi = round((bar.get("amount") or 0) / 1e8, 2)
    amount_yi_avg5 = None
    ma5 = ma10 = None
    above_ma5 = above_ma10 = None
    gap_pct = None
    if pre and pre > 0:
        gap_pct = round((bar["open"] / pre - 1.0) * 100, 2)
    if hist and len(hist) >= 2:
        prior = hist[:-1][-5:]
        if prior:
            amts = [(h.get("amount") or 0) / 1e8 for h in prior]
            amount_yi_avg5 = round(sum(amts) / len(amts), 4)
    if hist and len(hist) >= 5:
        closes = [h["close"] for h in hist[-5:]]
        ma5 = sum(closes) / 5
        above_ma5 = bar["close"] >= ma5
    if hist and len(hist) >= 10:
        closes10 = [h["close"] for h in hist[-10:]]
        ma10 = sum(closes10) / 10
        above_ma10 = bar["close"] >= ma10
    elif hist and len(hist) >= 5:
        # 上市初期不够 10 根时，用 MA5 代理，避免全拒
        above_ma10 = above_ma5
    return {
        "code": code,
        "name": name,
        "price": bar["close"],
        "pct": bar["pct"],
        "prev_pct": (prev.get("pct") if prev else None),
        "change": round(bar["close"] - pre, 3),
        "high": bar["high"],
        "low": bar["low"],
        "open": bar["open"],
        "preclose": pre,
        "amplitude": round((bar["high"] - bar["low"]) / pre * 100, 2) if pre else 0,
        "turnover": 0,
        "avg": bar.get("avg") or round((bar["high"] + bar["low"] + bar["close"]) / 3, 3),
        "amount_yi": amount_yi,
        "amount_yi_avg5": amount_yi_avg5,
        "ma5": round(ma5, 3) if ma5 else None,
        "ma10": round(ma10, 3) if ma10 else None,
        "above_ma5": above_ma5,
        "above_ma10": above_ma10,
        "gap_pct": gap_pct,
    }


def load_watchlist_stocks() -> list[dict]:
    path = ROOT / "watchlist.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    stocks = data.get("stocks") if isinstance(data, dict) else data
    out = []
    for s in stocks or []:
        if s.get("disabled"):
            continue
        out.append(
            {
                "code": s["code"],
                "name": s.get("name") or s["code"],
                "tags": s.get("tags") or ["全市场"],
                "boards": [],
                "flat_equal": True,
                "priority": int(s.get("priority") or 5),
            }
        )
    return out


def synth_sector_rows(sectors: list[dict], day_quotes: dict[str, dict], universe: list[dict]) -> list[dict]:
    board_members = {s["id"]: [] for s in sectors}
    for u in universe:
        for bid in u.get("boards") or []:
            if bid in board_members:
                board_members[bid].append(u["code"])
    rows = []
    for s in sectors:
        leaders = s.get("leaders") or []
        member_codes = board_members.get(s["id"]) or []
        sample_codes = list(dict.fromkeys(leaders + member_codes))
        qs = [day_quotes[c] for c in sample_codes if c in day_quotes and day_quotes[c].get("price")]
        if qs:
            avg_pct = sum(q["pct"] for q in qs) / len(qs)
            up = sum(1 for q in qs if q["pct"] > 0)
            down = sum(1 for q in qs if q["pct"] < 0)
            board = {
                "code": s.get("board"),
                "name": s.get("name"),
                "pct": round(avg_pct, 2),
                "up_count": up,
                "down_count": down,
                "net_inflow": 0,
            }
            leader_qs = {c: day_quotes[c] for c in leaders if c in day_quotes}
            if not leader_qs:
                top = sorted(qs, key=lambda q: q["pct"], reverse=True)[:5]
                leader_qs = {q["code"]: q for q in top}
        else:
            board = {
                "code": s.get("board"),
                "name": s.get("name"),
                "pct": 0,
                "up_count": 0,
                "down_count": 0,
                "net_inflow": 0,
            }
            leader_qs = {}
        rows.append(evaluate_sector(s, board, leader_qs))
    rows.sort(key=lambda r: (ROLE_RANK.get(r["month_role"], 9), -(r.get("live_score") or 0)))
    return rows


def index_payload(bars_by_key: dict[str, list[dict]], upto: str, keep: int = 60) -> dict:
    """只保留截至当日的最近 keep 根，供大盘打分（避免多年回测 O(n²)）。"""
    out = {}
    for key, name in [("sh", "上证"), ("sz", "深成"), ("cyb", "创指")]:
        raw = bars_by_key.get(key) or []
        # raw 已按日期升序；二分截到 upto
        lo, hi = 0, len(raw)
        while lo < hi:
            mid = (lo + hi) // 2
            if raw[mid]["date"] <= upto:
                lo = mid + 1
            else:
                hi = mid
        bars = raw[max(0, lo - keep) : lo]
        out[key] = {"name": name, "bars": bars}
    return out


def load_klines_cached(code: str) -> list[dict]:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{code}_{HIST_BEG}_{RANGE_END}.json"
    if path.exists():
        try:
            bars = json.loads(path.read_text(encoding="utf-8"))
            if bars:
                return bars
        except Exception:
            pass
    # 回退：已有长窗/近窗缓存（避免 beg 差几天导致全量重拉失败）
    for alt_beg, alt_end in (
        ("20111122", "20261111"),
        ("20251201", "20261111"),
        (HIST_BEG, RANGE_END),
    ):
        alt = CACHE / f"{code}_{alt_beg}_{alt_end}.json"
        if not alt.exists():
            continue
        try:
            bars = json.loads(alt.read_text(encoding="utf-8"))
        except Exception:
            continue
        if bars:
            return bars
    bars = fetch_klines(to_secid(code), HIST_BEG, RANGE_END)
    if bars:
        path.write_text(json.dumps(bars, ensure_ascii=False), encoding="utf-8")
    return bars


def yearly_stats(equity_curve: list[dict], trade_rows: list[dict], initial: float) -> list[dict]:
    """按自然年切段：年初权益、年末权益、年收益、买卖笔数、已实现盈亏。"""
    if not equity_curve:
        return []
    by_year_eq: dict[str, list[dict]] = {}
    for e in equity_curve:
        by_year_eq.setdefault(e["date"][:4], []).append(e)
    sells = [t for t in trade_rows if t["side"] == "sell"]
    buys = [t for t in trade_rows if t["side"] == "buy"]
    out = []
    prev_end = initial
    for year in sorted(by_year_eq.keys()):
        rows = by_year_eq[year]
        start_eq = rows[0]["equity"]
        end_eq = rows[-1]["equity"]
        # 相对上年收盘（第一年相对本金）
        base = prev_end
        y_buys = [t for t in buys if t["date"].startswith(year)]
        y_sells = [t for t in sells if t["date"].startswith(year)]
        realized = sum(float(t.get("pnl") or 0) for t in y_sells)
        win = sum(1 for t in y_sells if float(t.get("pnl") or 0) > 0)
        loss = sum(1 for t in y_sells if float(t.get("pnl") or 0) <= 0)
        out.append(
            {
                "year": year,
                "start_equity": round(start_eq, 2),
                "end_equity": round(end_eq, 2),
                "year_return_pct": round((end_eq / base - 1) * 100, 2) if base else 0,
                "buy_count": len(y_buys),
                "sell_count": len(y_sells),
                "realized_pnl": round(realized, 2),
                "win_sells": win,
                "loss_sells": loss,
                "sessions": len(rows),
            }
        )
        prev_end = end_eq
    return out


def explain_day(
    *,
    market: dict,
    build: dict,
    signal_rows: list[dict],
    actions: list[dict],
    positions: dict,
) -> dict:
    """解释当日为何空仓/不买，并列出可买候选。"""
    buysig = [r for r in signal_rows if (r.get("signal") or {}).get("action") == "可买"]
    buysig.sort(key=lambda r: (-(r["signal"].get("score") or 0), r["stock"]["code"]))
    top = []
    for r in buysig[:15]:
        s, sig, q = r["stock"], r["signal"], r["quote"]
        top.append(
            {
                "code": s["code"],
                "name": s.get("name"),
                "pct": q.get("pct"),
                "method": sig.get("method"),
                "score": sig.get("score"),
                "title": sig.get("title"),
                "tags": s.get("tags"),
            }
        )

    traded = [a for a in actions if a.get("type") in ("买入", "加仓", "卖出")]
    locked = [a for a in actions if a.get("type") == "卖出锁定"]

    reasons = []
    if not market.get("allow_build", True):
        reasons.append(f"大盘「{market.get('regime')}」禁止建仓：{market.get('outlook')}")
    if not build.get("allow"):
        reasons.append(f"建仓窗口关闭（{build.get('mode')}）：{build.get('reason')}")
    if build.get("allow") and not buysig:
        reasons.append("建仓允许，但全市场无个股A/B买点")
    if build.get("allow") and buysig and not any(a.get("type") in ("买入", "加仓") for a in actions):
        if len(positions) >= pt.MAX_POSITIONS:
            reasons.append(f"已满{pt.MAX_POSITIONS}只持仓，有可买也不再开新仓")
        else:
            reasons.append("有可买信号但未成交（资金/手数不足或已被更高优先级占满）")
    if positions and not traded and not locked:
        reasons.append("继续持有：无卖出信号")
    if not positions and not traded:
        if not reasons:
            reasons.append("空仓观望")
        empty_reason = "；".join(reasons)
    else:
        empty_reason = "；".join(reasons) if reasons else ""

    return {
        "market_regime": market.get("regime"),
        "market_score": market.get("score"),
        "market_outlook": market.get("outlook"),
        "build_mode": build.get("mode"),
        "build_allow": bool(build.get("allow")),
        "build_reason": build.get("reason"),
        "build_checks": (build.get("checks") or [])[:8],
        "buy_signal_count": len(buysig),
        "top_buy_candidates": top,
        "holdings": list(positions.keys()),
        "why_empty_or_no_buy": empty_reason,
        "action_types": [a.get("type") for a in actions],
    }


def run() -> dict:
    OUT.mkdir(exist_ok=True)
    # 回测不污染实盘状态
    pt.STATE_PATH = OUT / "backtest_state.json"
    pt.save_state = lambda state: None  # type: ignore

    sectors = load_sectors()
    if FLAT_MODE:
        # 扁平 v4：用自选池（每板 1～2 只），大幅降噪声；板块强度仍用 sectors 打分
        stocks = load_watchlist_stocks()
        # 补 boards 映射：按 tags 名称对 sectors
        name_to_id = {s["name"]: s["id"] for s in sectors}
        for st in stocks:
            for tag in st.get("tags") or []:
                if tag in name_to_id:
                    st.setdefault("boards", []).append(name_to_id[tag])
        print(f"universe size={len(stocks)} (flat watchlist)")
    else:
        stocks = build_universe(sectors)
        print(f"universe size={len(stocks)}")

    stock_bars: dict[str, list[dict]] = {}
    ok = 0
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(load_klines_cached, s["code"]): s for s in stocks}
        for i, fut in enumerate(as_completed(futs), 1):
            s = futs[fut]
            try:
                bars = fut.result()
            except Exception:
                bars = []
            stock_bars[s["code"]] = bars
            if bars:
                ok += 1
            if i % 80 == 0 or i == len(futs):
                print(f"klines {i}/{len(futs)} ok={ok}")

    idx_bars = {
        "sh": load_index_klines("1.000001"),
        "sz": load_index_klines("0.399001"),
        "cyb": load_index_klines("0.399006"),
    }
    calendar = [b["date"] for b in idx_bars["cyb"] if MONTH_BEG <= b["date"] <= MONTH_END]
    if not calendar:
        print(f"sessions 0（{MONTH_BEG}~{MONTH_END} 无交易日/K线为空），跳过")
        return {
            "period": f"{MONTH_BEG} ~ {MONTH_END}",
            "universe": len(stocks),
            "sessions": 0,
            "initial": pt.INITIAL_CASH,
            "final_equity": pt.INITIAL_CASH,
            "total_pnl": 0.0,
            "total_return_pct": 0.0,
            "max_drawdown_pct": 0.0,
            "buy_count": 0,
            "sell_count": 0,
            "realized_pnl": 0.0,
            "unrealized_pnl": 0.0,
            "win_sells": 0,
            "loss_sells": 0,
            "win_rate_pct": 0.0,
            "positions_end": {},
            "flat_mode": FLAT_MODE,
        }
    print("sessions", len(calendar), calendar[0], "->", calendar[-1])

    stock_maps: dict[str, dict[str, dict]] = {}
    stock_dates: dict[str, list[str]] = {}
    stock_date_idx: dict[str, dict[str, int]] = {}
    for c, bs in stock_bars.items():
        if not bs:
            continue
        m = bars_to_map(bs)
        dates = sorted(m.keys())
        stock_maps[c] = m
        stock_dates[c] = dates
        stock_date_idx[c] = {d: i for i, d in enumerate(dates)}
    name_of = {s["code"]: s.get("name") or s["code"] for s in stocks}

    state = pt.default_state()
    equity_curve = []
    markers = []
    daily_logs = []
    trade_rows = []  # 每笔成交扁平行
    peak_eq = pt.INITIAL_CASH
    max_dd = 0.0

    for di, day in enumerate(calendar):
        as_of = datetime.strptime(day + " 14:30:00", "%Y-%m-%d %H:%M:%S")
        pt._now = lambda d=as_of: d
        pt._today = lambda d=as_of: d.strftime("%Y-%m-%d")
        pt.is_trading_session = lambda now=None: (True, "回测日盘")

        quotes = {}
        for s in stocks:
            code = s["code"]
            m = stock_maps.get(code) or {}
            idx_map = stock_date_idx.get(code) or {}
            i = idx_map.get(day)
            if i is None:
                continue
            dates = stock_dates[code]
            prev = m[dates[i - 1]] if i > 0 else None
            # 近 10 根（含当日）供量能比 / MA5 / MA10
            hist = [m[dates[j]] for j in range(max(0, i - 9), i + 1)]
            quotes[code] = quote_from_bar(code, name_of[code], m[day], prev, hist=hist)
        if not quotes:
            continue

        market = assess_market_regime(index_payload(idx_bars, day))
        if FLAT_MODE:
            for s in stocks:
                s["flat_equal"] = True
            # 仍合成板块强度，用于 sector_ok（前 30%）
            sector_rows = synth_sector_rows(sectors, quotes, stocks)
            # 延续：先把昨日 sector_ok 挪到 sector_ok_prev
            for s in stocks:
                s["sector_ok_prev"] = s.get("sector_ok")
                s["sector_warm_prev"] = s.get("sector_warm")
            tag_sector_ok(stocks, sector_rows)
            # 自选赚钱效应（红盘占比）
            red = sum(1 for q in quotes.values() if float(q.get("pct") or 0) > 0)
            market["watch_breadth"] = round(red / max(1, len(quotes)), 3)
        else:
            sector_rows = synth_sector_rows(sectors, quotes, stocks)
            if DYNAMIC_MAIN:
                sector_rows = apply_dynamic_mainline(sector_rows)
                refresh_stock_tags(stocks, sector_rows)
        signal_rows = []
        for s in stocks:
            q = quotes.get(s["code"])
            if not q or not q.get("price"):
                continue
            signal_rows.append({"stock": s, "quote": q, "signal": evaluate(q, s)})

        result = pt.execute_tick(
            state,
            sector_rows=sector_rows,
            signal_rows=signal_rows,
            quotes=quotes,
            market=market,
            flat=FLAT_MODE,
        )
        state = result["state"]
        actions = result.get("actions") or []
        build = result.get("build") or {}

        day_trades = []
        for a in actions:
            if a.get("type") not in ("买入", "加仓", "卖出"):
                continue
            row = {
                "date": day,
                "type": a.get("type"),
                "side": "buy" if a["type"] in ("买入", "加仓") else "sell",
                "code": a.get("code"),
                "name": a.get("name"),
                "shares": a.get("shares"),
                "price": a.get("price"),
                "amount": a.get("amount"),
                "fee": a.get("fee"),
                "pnl": a.get("pnl"),
                "reason": a.get("reason"),
                "stop": a.get("stop"),
            }
            day_trades.append(row)
            trade_rows.append(row)
            markers.append(row)

        explain = explain_day(
            market=market,
            build=build,
            signal_rows=signal_rows,
            actions=actions,
            positions=state.get("positions") or {},
        )
        eq = pt._equity(state, quotes)
        equity_curve.append({"date": day, "equity": eq, "cash": float(state.get("cash") or 0)})
        if eq > peak_eq:
            peak_eq = eq
        if peak_eq > 0:
            dd = (eq / peak_eq - 1) * 100
            if dd < max_dd:
                max_dd = dd

        daily_logs.append(
            {
                "date": day,
                "equity": round(eq, 2),
                "cash": round(float(state.get("cash") or 0), 2),
                "positions": {
                    c: {
                        "name": p.get("name"),
                        "shares": p.get("shares"),
                        "cost": p.get("cost"),
                        "cost_amount": p.get("cost_amount"),
                        "last": (quotes.get(c) or {}).get("price"),
                    }
                    for c, p in (state.get("positions") or {}).items()
                },
                "trades": day_trades,
                **explain,
            }
        )

        if day_trades or di % PRINT_EVERY == 0 or di == len(calendar) - 1:
            print(
                day,
                "eq",
                round(eq, 1),
                "pos",
                list((state.get("positions") or {}).keys()) or "-",
                "trades",
                len(day_trades),
                explain["why_empty_or_no_buy"][:60] if explain["why_empty_or_no_buy"] else "有操作/持仓",
            )

    final_eq = equity_curve[-1]["equity"] if equity_curve else pt.INITIAL_CASH
    initial = pt.INITIAL_CASH
    sells = [t for t in trade_rows if t["side"] == "sell"]
    buys = [t for t in trade_rows if t["side"] == "buy"]
    win = [t for t in sells if (t.get("pnl") or 0) > 0]
    loss = [t for t in sells if (t.get("pnl") or 0) <= 0]
    realized = sum(t.get("pnl") or 0 for t in sells)

    last_day = calendar[-1]
    last_quotes = {}
    for s in stocks:
        m = stock_maps.get(s["code"]) or {}
        if last_day not in m:
            continue
        dates = sorted(m.keys())
        i = dates.index(last_day)
        prev = m[dates[i - 1]] if i > 0 else None
        last_quotes[s["code"]] = quote_from_bar(s["code"], name_of[s["code"]], m[last_day], prev)
    unrealized = 0.0
    for code, pos in (state.get("positions") or {}).items():
        q = last_quotes.get(code)
        if q:
            unrealized += (q["price"] - float(pos["cost"])) * int(pos["shares"])

    years = yearly_stats(equity_curve, trade_rows, initial)
    summary = {
        "period": f"{MONTH_BEG} ~ {MONTH_END}",
        "universe": len(stocks),
        "sessions": len(calendar),
        "initial": initial,
        "final_equity": round(final_eq, 2),
        "total_pnl": round(final_eq - initial, 2),
        "total_return_pct": round((final_eq / initial - 1) * 100, 2),
        "max_drawdown_pct": round(max_dd, 2),
        "buy_count": len(buys),
        "sell_count": len(sells),
        "realized_pnl": round(realized, 2),
        "unrealized_pnl": round(unrealized, 2),
        "win_sells": len(win),
        "loss_sells": len(loss),
        "win_rate_pct": round(len(win) / len(sells) * 100, 1) if sells else 0,
        "positions_end": {
            c: {"name": p.get("name"), "shares": p.get("shares"), "cost": p.get("cost")}
            for c, p in (state.get("positions") or {}).items()
        },
        "dynamic_main": DYNAMIC_MAIN,
        "flat_mode": FLAT_MODE,
        "caveat": (
            "股票池为当前板块成分并集（幸存者偏差）；"
            + (
                "扁平全市场：无主线前提，仅大盘仓位门+个股A/B+当日相对强势"
                if FLAT_MODE
                else (
                    "已启用按日 live 轮动主线"
                    if DYNAMIC_MAIN
                    else "板块叙事按现行 month_role，非历史主线还原"
                )
            )
        ),
        "yearly": years,
    }

    # ---- 成交明细 CSV ----
    trades_csv = OUT / f"backtest_{TAG}_trades.csv"
    with trades_csv.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["date", "type", "side", "code", "name", "shares", "price", "amount", "fee", "pnl", "stop", "reason"],
        )
        w.writeheader()
        for row in trade_rows:
            w.writerow(row)

    # ---- 每日决策 CSV ----
    daily_csv = OUT / f"backtest_{TAG}_daily.csv"
    with daily_csv.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "date",
                "equity",
                "cash",
                "holdings",
                "market_regime",
                "market_score",
                "build_mode",
                "build_allow",
                "buy_signal_count",
                "trade_count",
                "why_empty_or_no_buy",
                "build_reason",
                "top_candidates",
            ],
        )
        w.writeheader()
        for d in daily_logs:
            tops = d.get("top_buy_candidates") or []
            top_txt = " | ".join(
                f"{t['name']}({t['code']}) {t.get('method')}/{t.get('score')} {t.get('pct')}%" for t in tops[:8]
            )
            w.writerow(
                {
                    "date": d["date"],
                    "equity": d["equity"],
                    "cash": d["cash"],
                    "holdings": ",".join(d.get("holdings") or []),
                    "market_regime": d.get("market_regime"),
                    "market_score": d.get("market_score"),
                    "build_mode": d.get("build_mode"),
                    "build_allow": d.get("build_allow"),
                    "buy_signal_count": d.get("buy_signal_count"),
                    "trade_count": len(d.get("trades") or []),
                    "why_empty_or_no_buy": d.get("why_empty_or_no_buy"),
                    "build_reason": d.get("build_reason"),
                    "top_candidates": top_txt,
                }
            )

    # ---- 可读日报 / 年报 MD ----
    md_path = OUT / f"backtest_{TAG}_daily.md"
    if WRITE_DAILY_MD:
        lines = [
            f"# 回测日报 {MONTH_BEG} ~ {MONTH_END}",
            "",
            f"- 股票池：全配置板块成分股 **{len(stocks)}** 只",
            f"- 本金：{initial:.0f} → 期末：**{final_eq:.2f}**（{summary['total_return_pct']}%）",
            f"- 成交：买 {len(buys)} / 卖 {len(sells)}",
            "",
        ]
        for d in daily_logs:
            lines.append(f"## {d['date']}")
            lines.append(
                f"- 大盘：{d.get('market_regime')}（分{d.get('market_score')}）｜建仓：{d.get('build_mode')}（{'允许' if d.get('build_allow') else '禁止'}）"
            )
            lines.append(
                f"- 资产：{d['equity']}｜现金：{d['cash']}｜持仓：{','.join(d.get('holdings') or []) or '空仓'}"
            )
            if d.get("why_empty_or_no_buy"):
                lines.append(f"- **为何空仓/不买**：{d['why_empty_or_no_buy']}")
            trades = d.get("trades") or []
            if trades:
                lines.append("- **成交明细**：")
                for t in trades:
                    pnl = t.get("pnl")
                    pnl_s = f" 盈亏{pnl:+.2f}" if pnl is not None else ""
                    lines.append(
                        f"  - {t['type']} {t['name']}({t['code']}) {t['shares']}股 @{t['price']}{pnl_s}｜{t.get('reason')}"
                    )
            lines.append("")
        md_path.write_text("\n".join(lines), encoding="utf-8")
    else:
        # 多年：写年报摘要，避免上万行 MD
        md_path = OUT / f"backtest_{TAG}_yearly.md"
        lines = [
            f"# 长周期回测年报 {MONTH_BEG} ~ {MONTH_END}",
            "",
            f"- 股票池：**{len(stocks)}** 只（当前板块成分，有幸存者偏差）",
            f"- 本金：{initial:.0f} → 期末：**{final_eq:.2f}**（累计 {summary['total_return_pct']}%）",
            f"- 最大回撤：{summary['max_drawdown_pct']}%",
            f"- 成交：买 {len(buys)} / 卖 {len(sells)}｜胜率 {summary['win_rate_pct']}%",
            "",
            "| 年 | 年末权益 | 年收益% | 买/卖 | 已实现盈亏 | 胜/负 |",
            "|--|--|--|--|--|--|",
        ]
        for y in years:
            lines.append(
                f"| {y['year']} | {y['end_equity']:.0f} | {y['year_return_pct']:+.2f} | "
                f"{y['buy_count']}/{y['sell_count']} | {y['realized_pnl']:.0f} | "
                f"{y['win_sells']}/{y['loss_sells']} |"
            )
        lines.append("")
        lines.append(f"> {summary['caveat']}")
        md_path.write_text("\n".join(lines), encoding="utf-8")

    # JSON：短区间全量；长区间只留 summary + trades，避免上百 MB
    summary_payload = {"summary": summary, "trades": trade_rows}
    if WRITE_FULL_JSON:
        summary_payload["daily"] = daily_logs
    (OUT / f"backtest_{TAG}_summary.json").write_text(
        json.dumps(summary_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 图
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial Unicode MS", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, axes = plt.subplots(2, 1, figsize=(14, 8), gridspec_kw={"height_ratios": [2.2, 1.2]})
    xs = list(range(len(equity_curve)))
    eqs = [e["equity"] for e in equity_curve]
    ax = axes[0]
    ax.plot(xs, eqs, color="#5b9fd4", lw=1.4, label="总资产")
    ax.axhline(initial, color="#8b9bb0", ls="--", lw=1, label="本金20万")
    eq_by_date = {e["date"]: e["equity"] for e in equity_curve}
    # 买卖点过多时稀疏画，避免糊成一片
    date_to_x = {e["date"]: i for i, e in enumerate(equity_curve)}
    step = max(1, len(markers) // 500) if markers else 1
    for mi, m in enumerate(markers):
        if step > 1 and mi % step != 0:
            continue
        eq_that = eq_by_date.get(m["date"])
        xi = date_to_x.get(m["date"])
        if eq_that is None or xi is None:
            continue
        if m["side"] == "buy":
            ax.scatter([xi], [eq_that], marker="^", s=18, color="#3dd68c", zorder=5, alpha=0.7)
        else:
            ax.scatter([xi], [eq_that], marker="v", s=18, color="#f07178", zorder=5, alpha=0.7)
    ax.set_title(f"全板块回测 {MONTH_BEG}~{MONTH_END}（{len(stocks)}只）")
    ax.set_ylabel("总资产")
    ax.grid(True, alpha=0.25)
    ax.legend(loc="best")
    # x 轴每年一个刻度
    tick_idx = [i for i, e in enumerate(equity_curve) if e["date"].endswith("-01-04") or i == 0 or i == len(xs) - 1]
    if len(tick_idx) < 3:
        tick_idx = list(range(0, len(xs), max(1, len(xs) // 12)))
    ax.set_xticks(tick_idx)
    ax.set_xticklabels([equity_curve[i]["date"][:7] for i in tick_idx], rotation=45, fontsize=8)
    ax2 = axes[1]
    rets = [(e["equity"] / initial - 1) * 100 for e in equity_curve]
    ax2.fill_between(xs, rets, 0, where=[r >= 0 for r in rets], color="#3dd68c", alpha=0.35)
    ax2.fill_between(xs, rets, 0, where=[r < 0 for r in rets], color="#f07178", alpha=0.35)
    ax2.plot(xs, rets, color="#5b9fd4", lw=1)
    ax2.axhline(0, color="#8b9bb0", lw=1)
    ax2.set_ylabel("累计%")
    ax2.grid(True, alpha=0.25)
    ax2.set_xticks(tick_idx)
    ax2.set_xticklabels([equity_curve[i]["date"][:7] for i in tick_idx], rotation=45, fontsize=8)
    fig.tight_layout()
    chart_path = OUT / f"backtest_{TAG}.png"
    fig.savefig(chart_path, dpi=140)
    plt.close(fig)

    import importlib

    importlib.reload(pt)

    print("\n==== FINAL ====")
    print(json.dumps({k: v for k, v in summary.items() if k != "yearly"}, ensure_ascii=False, indent=2))
    print("\n==== YEARLY ====")
    for y in years:
        print(
            f"{y['year']}: end={y['end_equity']:.0f} ret={y['year_return_pct']:+.2f}% "
            f"buys={y['buy_count']} sells={y['sell_count']} realized={y['realized_pnl']:.0f} "
            f"W/L={y['win_sells']}/{y['loss_sells']}"
        )
    print("trades_csv:", trades_csv)
    print("daily_csv:", daily_csv)
    print("report:", md_path)
    print("chart:", chart_path)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Honoka stock-signal 全板块回测")
    parser.add_argument("--from", dest="beg", default="2026-01-01", help="起始日 YYYY-MM-DD")
    parser.add_argument("--to", dest="end", default="2026-11-11", help="结束日 YYYY-MM-DD")
    parser.add_argument("--tag", default=None, help="输出文件前缀")
    parser.add_argument(
        "--dynamic-main",
        action="store_true",
        help="按当日板块强度轮动主线（长周期验证用）",
    )
    parser.add_argument(
        "--flat",
        action="store_true",
        help="无视主线/板块，全市场一视同仁（仅大盘门+个股信号+相对强势）",
    )
    args = parser.parse_args()
    configure(
        beg=args.beg,
        end=args.end,
        tag=args.tag,
        dynamic_main=args.dynamic_main,
        flat=args.flat,
    )
    print(
        f"config {MONTH_BEG} -> {MONTH_END} tag={TAG} hist_pad={HIST_BEG} "
        f"dynamic_main={DYNAMIC_MAIN} flat={FLAT_MODE}"
    )
    run()
