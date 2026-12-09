# 买入点判定：对应对话约定
# A = 回踩后再上；B = 主线/跟风强势确认（浅回或站稳均价，不追末端）
from __future__ import annotations

from typing import Any


def _near(price: float, level: float, tol_pct: float = 0.8) -> bool:
    if level <= 0 or price <= 0:
        return False
    return abs(price - level) / level * 100 <= tol_pct


def _pct_from(base: float, price: float) -> float:
    if base <= 0:
        return 0.0
    return (price - base) / base * 100


def evaluate(quote: dict[str, Any], item: dict[str, Any] | None = None) -> dict[str, Any]:
    item = item or {}
    if item.get("disabled"):
        return {
            "action": "忽略",
            "method": None,
            "score": 0,
            "title": "已移出观察",
            "reason": item.get("notes") or "disabled",
            "levels": {},
        }

    price = quote["price"]
    open_ = quote["open"]
    high = quote["high"]
    low = quote["low"]
    pre = quote["preclose"]
    pct = quote["pct"]
    avg = quote.get("avg")
    tags = item.get("tags") or []
    # flat_equal：全市场一视同仁，不因「主线」标签放宽/收紧
    is_main = bool(item.get("flat_equal")) or ("主线" in tags)

    custom_support = item.get("support") is not None
    custom_reclaim = item.get("reclaim") is not None
    support = float(item["support"]) if custom_support else None
    reclaim = float(item["reclaim"]) if custom_reclaim else pre
    breakout = float(item["breakout"]) if item.get("breakout") is not None else None

    # 展示用参考支撑（不等于「已完成回踩」）
    ref_support = support if support is not None else (min(open_, pre) if min(open_, pre) > 0 else low)

    off_high_pct = ((high - price) / pre * 100) if pre and high else 0
    bounce_from_low_pct = ((price - low) / pre * 100) if pre and low else 0

    levels = {
        "support": round(support, 3) if support is not None else round(ref_support, 3),
        "reclaim": round(reclaim, 3) if reclaim else None,
        "breakout": round(breakout, 3) if breakout else None,
        "open": open_,
        "preclose": pre,
        "high": high,
        "low": low,
        "avg": avg,
    }

    # ---------- 硬性排除 ----------
    if pct >= 9.5:
        return _result("不买", None, 0, "接近/触及涨停", "涨停门口不追，等开板回踩", levels)
    if pct >= 7.0 and off_high_pct < 1.0:
        return _result("不买", None, 1, "加速末端", f"涨幅已 {pct:.1f}% 且贴近今高，属泄愤追高区", levels)

    # ---------- 买法 B：强势确认（主线优先，跟风更严）----------
    # 抬高涨幅下限 + 要求收在当日区间上半，过滤「微红脉冲」假 B（5月连亏主因）
    hold_open = price >= open_ * 0.998
    hold_avg = avg is None or price >= avg * 0.997
    day_mid = (high + low) / 2 if high != low else price
    upper_half = price >= day_mid
    shallow = off_high_pct <= (2.0 if is_main else 1.3)
    mild_gain = 2.0 <= pct < (6.5 if is_main else 5.0)
    # 下跌过程中破均价，不给 B（避免「还在砸却显示可买」）
    strong_b = hold_open and hold_avg and shallow and mild_gain and price >= pre and upper_half

    if strong_b:
        title = "买法B：强势确认"
        who = "全市场" if item.get("flat_equal") else ("主线" if is_main else "跟风")
        reason = (
            f"{who}红盘站稳开盘"
            + (f"/均价{avg}" if avg else "")
            + f"，涨 {pct:.1f}% 且距今高仅回吐 {off_high_pct:.1f}%、收在上半区"
            + "；可小仓，破开盘或均价离开"
        )
        # 扁平一视同仁略抬分，方便与自动撮合门槛对齐
        score = 85 if (is_main or item.get("flat_equal")) else 62
        return _result("可买", "B", score, title, reason, levels)

    # 浅回不再直接「可买」进自动撮合，只提示观望，等再确认
    soft_b = (
        hold_open
        and hold_avg
        and 1.5 < off_high_pct <= 3.5
        and 0.5 <= pct < 7.0
        and price >= pre
    )
    if soft_b and is_main:
        return _result(
            "观望",
            "B-浅回",
            55,
            "买法B：主线浅回待确认",
            f"主线从今高回吐 {off_high_pct:.1f}% 仍站开盘/均价，先观察是否再站稳；不自动开仓",
            levels,
        )

    # ---------- 买法 A：回踩后再上（严格）----------
    # 旧逻辑把「今低」当成支撑，导致低点=支撑恒成立，下跌中也狂出可买A。
    # 新逻辑要求：1) 低点真正跌破 reclaim；2) 现价收回；3) 有反弹质量（站均或明显离低点）；4) 未破开盘失控。
    near_support = False
    if support is not None:
        near_support = _near(price, support, 1.2) or (
            low > 0 and _near(low, support, 1.2) and price >= support * 0.995
        )

    washed_below_reclaim = reclaim and low <= reclaim * 0.992  # 至少约 0.8% 洗下去
    washed_to_custom = bool(
        support is not None and low <= support * 1.005 and low <= (reclaim or support) * 0.998
    )
    reclaimed = bool(reclaim and price >= reclaim * 1.001)
    bounce_ok = bounce_from_low_pct >= 1.0 and (hold_avg or price >= open_)
    not_freefall = hold_open or (avg is not None and price >= avg * 0.995)

    if (washed_below_reclaim or washed_to_custom) and reclaimed and bounce_ok and not_freefall:
        # 无自定义价位时，要求洗破昨收更多，避免「开盘附近晃一下」就算A
        deep_enough = washed_to_custom or (low <= reclaim * 0.985)
        if deep_enough:
            if is_main or item.get("flat_equal"):
                score = 82
            else:
                score = 55
            return _result(
                "可买",
                "A",
                score,
                "买法A：回踩收回",
                f"低点{low}跌破后收回 {reclaim}，并有反弹质量；破{reclaim}失效",
                levels,
            )

    # 突破买点（自定义 breakout）
    if breakout and price >= breakout and pct < 7.5 and hold_avg and hold_open:
        return _result(
            "可买",
            "突破",
            68,
            "突破确认",
            f"放量站上突破位 {breakout}（请人工确认量能）；回抽跌破则走",
            levels,
        )

    # ---------- 观望：接近买点但未完成 ----------
    if avg is not None and price < avg and off_high_pct >= 2.0 and not hold_open:
        return _result(
            "观望",
            None,
            22,
            "冲高回落中",
            "从今高回落且破开/破均，属下跌过程，不构成A/B买点",
            levels,
        )

    if reclaim and price < reclaim and (near_support or (support is None and _near(price, reclaim, 1.5))):
        return _result(
            "观望",
            "A-等待",
            40,
            "靠近支撑，等收回",
            f"需明显跌破后再放量站回 {reclaim}；下跌中途不提前点可买",
            levels,
        )

    if pre and price < pre and pct > -3:
        return _result(
            "观望",
            None,
            30,
            "弱于昨收",
            "先等站回昨收/开盘再谈买法B，不要阴跌抄",
            levels,
        )

    if pct >= 5 and off_high_pct < 2:
        return _result(
            "观望",
            None,
            25,
            "偏强但已高",
            "想做只能等明确浅回踩住均价；现价追仍差",
            levels,
        )

    return _result(
        "观望",
        None,
        20,
        "无清晰买点",
        item.get("notes") or "不满足A回踩收回，也不满足B强势确认",
        levels,
    )


def _result(action, method, score, title, reason, levels) -> dict[str, Any]:
    return {
        "action": action,
        "method": method,
        "score": score,
        "title": title,
        "reason": reason,
        "levels": levels,
    }
