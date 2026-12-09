# 板块强度与「当月主线」判定
# 区分：配置里的 month_role（月度叙事） vs 盘面 live 强度（今天强不强）
from __future__ import annotations

from typing import Any


def _leader_stats(quotes: dict[str, dict], codes: list[str]) -> dict[str, Any]:
    rows = [quotes[c] for c in codes if c in quotes and quotes[c].get("price")]
    if not rows:
        return {
            "count": 0,
            "avg_pct": None,
            "hold_open_ratio": None,
            "hold_avg_ratio": None,
            "max_pct": None,
            "names": [],
        }
    n = len(rows)
    hold_open = sum(1 for r in rows if r["price"] >= r["open"])
    hold_avg = sum(1 for r in rows if r.get("avg") is None or r["price"] >= r["avg"])
    return {
        "count": n,
        "avg_pct": round(sum(r["pct"] for r in rows) / n, 2),
        "hold_open_ratio": round(hold_open / n, 2),
        "hold_avg_ratio": round(hold_avg / n, 2),
        "max_pct": round(max(r["pct"] for r in rows), 2),
        "names": [f"{r['name']}{r['pct']:+.1f}%" for r in rows],
    }


def evaluate_sector(
    sector: dict[str, Any],
    board: dict[str, Any] | None,
    leader_quotes: dict[str, dict],
) -> dict[str, Any]:
    role = sector.get("month_role") or "观察"
    leaders = _leader_stats(leader_quotes, sector.get("leaders") or [])

    board_pct = board.get("pct") if board else None
    up = board.get("up_count") if board else None
    down = board.get("down_count") if board else None
    breadth = None
    if up is not None and down is not None and (up + down) > 0:
        breadth = round(up / (up + down), 2)

    # 盘面强度分 0-100（与是否「月主线」分开）
    live = 40
    reasons = []
    if board_pct is not None:
        if board_pct >= 3:
            live += 25
            reasons.append(f"板块+{board_pct}%")
        elif board_pct >= 1.5:
            live += 15
            reasons.append(f"板块+{board_pct}%")
        elif board_pct >= 0.5:
            live += 8
            reasons.append(f"板块偏红+{board_pct}%")
        elif board_pct <= -1:
            live -= 20
            reasons.append(f"板块偏弱{board_pct}%")
        else:
            reasons.append(f"板块{board_pct:+.2f}%")

    if breadth is not None:
        if breadth >= 0.85:
            live += 15
            reasons.append(f"涨跌比优({up}:{down})")
        elif breadth >= 0.7:
            live += 8
            reasons.append(f"涨跌比尚可({up}:{down})")
        elif breadth < 0.45:
            live -= 12
            reasons.append(f"涨跌比差({up}:{down})")

    if leaders["avg_pct"] is not None:
        if leaders["avg_pct"] >= 4:
            live += 12
        elif leaders["avg_pct"] >= 2:
            live += 6
        elif leaders["avg_pct"] < 0:
            live -= 8
        if leaders["hold_open_ratio"] is not None:
            if leaders["hold_open_ratio"] >= 0.6:
                live += 8
                reasons.append("龙头多站开盘")
            elif leaders["hold_open_ratio"] <= 0.3:
                live -= 10
                reasons.append("龙头多破开盘·午后兑现风险")
        if leaders["names"]:
            reasons.append("样本: " + "、".join(leaders["names"][:4]))

    live = max(0, min(100, live))

    # 月度定性：配置角色 + 今日是否匹配
    if role == "主线":
        if live >= 70:
            label = "当月主线·今日确认"
            tone = "main"
        elif live >= 50:
            label = "当月主线·震荡消化"
            tone = "main-soft"
        else:
            label = "当月主线·今日偏弱"
            tone = "main-weak"
    elif role == "主线跟风":
        label = "主线跟风" + ("·今日活跃" if live >= 60 else "·等待映射")
        tone = "follow"
    elif role == "支线":
        label = "支线脉冲" if live >= 65 else "支线观望"
        tone = "side"
    elif role == "情绪":
        label = "情绪炒作·不作月主线" if live >= 55 else "情绪退潮"
        tone = "emotion"
    else:
        # 扁平/观察：按当日强度展示，不再暗示「升格主线」
        if live >= 75:
            label = "今日强势"
            tone = "main"
        elif live >= 55:
            label = "今日活跃"
            tone = "follow"
        elif live >= 40:
            label = "中性观望"
            tone = "watch"
        else:
            label = "今日偏弱"
            tone = "main-weak"

    advice = _advice(role, live, leaders)
    return {
        "id": sector["id"],
        "name": sector["name"],
        "month_role": role,
        "label": label,
        "tone": tone,
        "live_score": live,
        "board": board,
        "leaders": leaders,
        "breadth": breadth,
        "reasons": reasons,
        "advice": advice,
        "notes": sector.get("notes") or "",
    }


def _advice(role: str, live: int, leaders: dict) -> str:
    broken = leaders.get("hold_open_ratio") is not None and leaders["hold_open_ratio"] <= 0.3
    if role == "主线":
        if live >= 70 and not broken:
            return "主线可做：优先强势龙头的A/B买点，不追末端"
        if broken:
            return "主线仍在，但龙头破开：等收回开盘/均价，别下午兑现段加仓"
        return "主线叙事保留，今日偏弱则降频，只做回流确认"
    if role == "主线跟风":
        return "仓位小于主线矛；主线弱时跟风先减"
    if role == "支线":
        return "最多脉冲仓；不能因为支线强就换成全仓支线"
    if role == "情绪":
        return "可热不可恋；天量/直线后不作隔夜主逻辑"
    if live >= 70 and not broken:
        return "板块偏强：对照自选里该板样本的 A/B 买点，一视同仁"
    if broken:
        return "样本龙头偏弱：先等站回开盘/均价，不急着开仓"
    return "强度一般：只跟踪，不因板块名加仓"


def tag_sector_ok(stocks: list[dict], sector_rows: list[dict], *, top_pct: float = 0.30) -> None:
    """扁平用：个股所属板块 live 进入当日 top_pct 才 sector_ok=True；另标 warm=前50%。"""
    if not sector_rows:
        for s in stocks:
            s["sector_ok"] = True
            s["sector_warm"] = True
        return
    scores = sorted((float(r.get("live_score") or 0) for r in sector_rows), reverse=True)
    cut = scores[max(0, int(len(scores) * top_pct) - 1)] if scores else 0
    warm_cut = scores[max(0, int(len(scores) * 0.50) - 1)] if scores else 0
    live_by_name = {r.get("name"): float(r.get("live_score") or 0) for r in sector_rows}
    live_by_id = {r.get("id"): float(r.get("live_score") or 0) for r in sector_rows}
    for s in stocks:
        best = 0.0
        for tag in s.get("tags") or []:
            if tag in live_by_name:
                best = max(best, live_by_name[tag])
        for bid in s.get("boards") or []:
            if bid in live_by_id:
                best = max(best, live_by_id[bid])
        s["sector_ok"] = best >= cut if live_by_name else True
        s["sector_warm"] = best >= warm_cut if live_by_name else True


def rank_hot_boards(boards: list[dict[str, Any]], limit: int = 12) -> list[dict[str, Any]]:
    """今日概念热度榜（≠当月主线）。"""
    rows = sorted(boards, key=lambda b: b.get("pct") or -999, reverse=True)
    out = []
    for b in rows[:limit]:
        out.append(
            {
                "code": b.get("code"),
                "name": b.get("name"),
                "pct": b.get("pct"),
                "up_count": b.get("up_count"),
                "down_count": b.get("down_count"),
                "hint": "今日概念热度；对照关注池强度，无主线特权",
            }
        )
    return out
