# 动态当月主线：有清晰主线则叙事建仓，否则扁平一视同仁；主线轮动可切换
# 对应第 3 跳作品加厚：盘面驱动角色，而不是写死 sectors.json
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
STATE_PATH = ROOT / "mainline_state.json"

# 认定主线的硬门槛（防一日脉冲升格）
MIN_LIVE = 72
MIN_BOARD_PCT = 1.0
MIN_GAP_VS_SECOND = 8.0
# 已有主线：跌破此分才考虑卸任；挑战者需连续命中才夺位
KEEP_LIVE = 58
SWITCH_HITS_NEED = 2
HISTORY_KEEP = 24


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def load_state() -> dict[str, Any]:
    if not STATE_PATH.exists():
        return {
            "mode": "flat",
            "main_ids": [],
            "follow_ids": [],
            "thesis": "尚未识别主线，扁平一视同仁",
            "history": [],
            "pending_switch": None,
            "updated": None,
        }
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {
            "mode": "flat",
            "main_ids": [],
            "follow_ids": [],
            "thesis": "状态损坏，暂扁平",
            "history": [],
            "pending_switch": None,
            "updated": None,
        }


def save_state(state: dict[str, Any]) -> None:
    state["updated"] = _now()
    STATE_PATH.write_text(
        json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _persist_count(history: list[dict], sector_id: str, lookback: int = 5) -> int:
    """近若干次快照里，该板块进入 Top3 的次数。"""
    hits = 0
    for snap in history[-lookback:]:
        tops = snap.get("top") or []
        ids = {t.get("id") for t in tops[:3]}
        if sector_id in ids:
            hits += 1
    return hits


def _snapshot_top(sector_rows: list[dict[str, Any]], n: int = 5) -> list[dict[str, Any]]:
    ranked = sorted(sector_rows, key=lambda r: float(r.get("live_score") or 0), reverse=True)
    out = []
    for r in ranked[:n]:
        board = r.get("board") or {}
        out.append(
            {
                "id": r.get("id"),
                "name": r.get("name"),
                "live_score": float(r.get("live_score") or 0),
                "board_pct": board.get("pct"),
            }
        )
    return out


def _is_clear_candidate(row: dict[str, Any], gap: float, persist: int) -> bool:
    live = float(row.get("live_score") or 0)
    bp = (row.get("board") or {}).get("pct")
    if live < MIN_LIVE:
        return False
    if bp is None or float(bp) < MIN_BOARD_PCT:
        return False
    # 领先明显，或近期多次出现在前列 → 更像「当月」而非一日游
    return gap >= MIN_GAP_VS_SECOND or persist >= 2


def detect_and_apply(
    sector_rows: list[dict[str, Any]],
    *,
    persist: bool = True,
) -> dict[str, Any]:
    """
    根据当日板块强度识别主线；写回 sector_rows 的 month_role。
    返回：mode(flat|mainline)、thesis、main/follow、flat(bool)、state 摘要。
    """
    state = load_state()
    history = list(state.get("history") or [])
    top_snap = _snapshot_top(sector_rows, 5)
    history.append({"ts": _now(), "date": _today(), "top": top_snap})
    history = history[-HISTORY_KEEP:]
    state["history"] = history

    by_id = {r.get("id"): r for r in sector_rows if r.get("id")}
    ranked = sorted(sector_rows, key=lambda r: float(r.get("live_score") or 0), reverse=True)
    if not ranked:
        state["mode"] = "flat"
        state["main_ids"] = []
        state["follow_ids"] = []
        state["thesis"] = "关注池为空，扁平"
        state["pending_switch"] = None
        if persist:
            save_state(state)
        return _result(state, flat=True)

    top = ranked[0]
    second = ranked[1] if len(ranked) > 1 else None
    top_live = float(top.get("live_score") or 0)
    second_live = float(second.get("live_score") or 0) if second else 0.0
    gap = top_live - second_live
    persist_hits = _persist_count(history, str(top.get("id") or ""), 5)

    current_mains = [i for i in (state.get("main_ids") or []) if i in by_id]
    current_main = by_id.get(current_mains[0]) if current_mains else None
    current_live = float(current_main.get("live_score") or 0) if current_main else 0.0

    chosen_id: str | None = None
    follow_ids: list[str] = []
    pending = state.get("pending_switch")

    # ---------- 决策：保有 / 切换 / 扁平 ----------
    if current_main and current_live >= KEEP_LIVE:
        # 主线仍活着：挑战者需更强且连续命中才换
        challenger_ok = _is_clear_candidate(top, gap, persist_hits) and str(top.get("id")) != str(
            current_main.get("id")
        )
        if challenger_ok and top_live >= current_live + 8:
            if (
                isinstance(pending, dict)
                and pending.get("to_id") == top.get("id")
            ):
                hits = int(pending.get("hits") or 0) + 1
            else:
                hits = 1
            if hits >= SWITCH_HITS_NEED:
                chosen_id = str(top.get("id"))
                pending = None
            else:
                chosen_id = str(current_main.get("id"))
                pending = {"to_id": top.get("id"), "name": top.get("name"), "hits": hits}
        else:
            chosen_id = str(current_main.get("id"))
            pending = None
    else:
        # 无主线或主线已熄：看今日是否够格升格
        if _is_clear_candidate(top, gap, persist_hits):
            chosen_id = str(top.get("id"))
            pending = None
        else:
            chosen_id = None
            pending = None

    state["pending_switch"] = pending

    if chosen_id and chosen_id in by_id:
        main_row = by_id[chosen_id]
        # 跟风：除主线外，live≥62 且距主线不太远的前 1～2 名
        follows = []
        for r in ranked:
            rid = str(r.get("id") or "")
            if rid == chosen_id:
                continue
            live = float(r.get("live_score") or 0)
            if live < 62:
                continue
            if float(main_row.get("live_score") or 0) - live > 18:
                continue
            follows.append(rid)
            if len(follows) >= 2:
                break
        follow_ids = follows
        state["mode"] = "mainline"
        state["main_ids"] = [chosen_id]
        state["follow_ids"] = follow_ids
        follow_names = "、".join(
            (by_id[i].get("name") or i) for i in follow_ids if i in by_id
        )
        bp = (main_row.get("board") or {}).get("pct")
        state["thesis"] = (
            f"动态主线「{main_row.get('name')}」"
            f"（分{float(main_row.get('live_score') or 0):.0f}"
            f"{f'/板+{bp}%' if bp is not None else ''}）"
            + (f"；跟风：{follow_names}" if follow_names else "")
            + "。主线转弱或被连续更强板块取代时自动切换；不够清晰则回扁平。"
        )
        # 写回角色
        for r in sector_rows:
            rid = str(r.get("id") or "")
            if rid == chosen_id:
                r["month_role"] = "主线"
                r["dynamic_role"] = True
            elif rid in follow_ids:
                r["month_role"] = "主线跟风"
                r["dynamic_role"] = True
            else:
                r["month_role"] = "观察"
                r["dynamic_role"] = True
        # 刷新 label（evaluate 已算过；按角色重贴简短标签）
        for r in sector_rows:
            live = float(r.get("live_score") or 0)
            role = r.get("month_role")
            if role == "主线":
                r["label"] = (
                    "动态主线·今日确认"
                    if live >= 70
                    else ("动态主线·震荡消化" if live >= 50 else "动态主线·今日偏弱")
                )
                r["tone"] = "main" if live >= 70 else ("main-soft" if live >= 50 else "main-weak")
                r["advice"] = "主线可做：优先该板龙头 A/B，不追末端；破开盘先等回流"
            elif role == "主线跟风":
                r["label"] = "动态跟风" + ("·活跃" if live >= 60 else "·等待")
                r["tone"] = "follow"
                r["advice"] = "仓位小于主线矛；主线弱时跟风先减"
        flat = False
    else:
        state["mode"] = "flat"
        state["main_ids"] = []
        state["follow_ids"] = []
        why = f"头号「{top.get('name')}」分{top_live:.0f}、领先{gap:.0f}"
        if top_live < MIN_LIVE:
            why += f"（<{MIN_LIVE}，不够主线）"
        elif gap < MIN_GAP_VS_SECOND and persist_hits < 2:
            why += "（领先不够且持续性不足）"
        state["thesis"] = f"未识别清晰当月主线（{why}）→ 扁平一视同仁，只看大盘进攻+个股A/B。"
        for r in sector_rows:
            r["month_role"] = "观察"
            r["dynamic_role"] = True
        flat = True

    if persist:
        save_state(state)
    return _result(state, flat=flat)


def _result(state: dict[str, Any], *, flat: bool) -> dict[str, Any]:
    return {
        "mode": state.get("mode") or ("flat" if flat else "mainline"),
        "flat": flat,
        "thesis": state.get("thesis") or "",
        "main_ids": list(state.get("main_ids") or []),
        "follow_ids": list(state.get("follow_ids") or []),
        "pending_switch": state.get("pending_switch"),
        "updated": state.get("updated"),
    }


def annotate_stocks_for_mainline(
    stocks: list[dict],
    sector_rows: list[dict],
    *,
    flat: bool,
) -> list[dict]:
    """主线模式下给主线板块成分打上「主线」标签，供买法 B 加权；扁平则 flat_equal。"""
    if flat:
        return [{**s, "flat_equal": True} for s in stocks]
    main_names = {
        r.get("name") for r in sector_rows if r.get("month_role") == "主线"
    }
    follow_names = {
        r.get("name") for r in sector_rows if r.get("month_role") == "主线跟风"
    }
    out = []
    for s in stocks:
        tags = list(s.get("tags") or [])
        hit_main = any(t in main_names for t in tags)
        hit_follow = any(t in follow_names for t in tags)
        extra = []
        if hit_main and "主线" not in tags:
            extra.append("主线")
        if hit_follow and "主线跟风" not in tags and not hit_main:
            extra.append("主线跟风")
        ns = {**s, "flat_equal": False}
        if extra:
            ns["tags"] = tags + extra
        out.append(ns)
    return out
