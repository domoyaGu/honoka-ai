# 建仓时机：个股买点与大盘环境分离
# 扁平（现行 v7）：不看大盘走势门；强势个股（A/B+指标+观察）可直接买；大盘仅软调仓位
# 主线模式（保留）：主线窗口达标才允许开仓
from __future__ import annotations

from typing import Any


def assess_build_window(
    sector_rows: list[dict[str, Any]],
    market: dict[str, Any] | None = None,
    *,
    flat: bool = False,
) -> dict[str, Any]:
    checks: list[str] = []
    market = market or {}

    # ---------- 扁平：不看大盘禁开；有强势股即可扫 ----------
    if flat:
        return _assess_flat_build(market, checks)

    # ---------- 0) 大盘环境一票否决 / 仓位上限 ----------
    if market:
        checks.append(f"大盘{market.get('regime')}分{market.get('score')}")
        if not market.get("allow_build", True):
            return {
                "allow": False,
                "mode": "禁止建仓",
                "reason": f"大盘环境「{market.get('regime')}」：{market.get('outlook')}",
                "size_factor": 0.0,
                "strict": True,
                "checks": (checks + (market.get("checks") or []))[-14:],
                "market": market,
            }

    mains = [s for s in sector_rows if s.get("month_role") == "主线"]
    follows = [s for s in sector_rows if s.get("month_role") == "主线跟风"]
    emotions = [s for s in sector_rows if s.get("month_role") == "情绪"]
    sides = [s for s in sector_rows if s.get("month_role") == "支线"]

    if not mains:
        return _deny("禁止建仓", "未配置主线板块", checks, market)

    main_ok = [_main_ready(s, checks) for s in mains]
    ready = [s for s, ok in zip(mains, main_ok) if ok]
    almost = [s for s in mains if _main_almost(s)]

    emo_score = max((s.get("live_score") or 0 for s in emotions), default=0)
    follow_score = max((s.get("live_score") or 0 for s in follows), default=0)
    side_score = max((s.get("live_score") or 0 for s in sides), default=0)
    best_main = max((s.get("live_score") or 0 for s in mains), default=0)

    if emo_score >= 70 and emo_score >= best_main + 10:
        checks.append(f"情绪live{emo_score}>主线{best_main}")
        return _deny("禁止建仓", "情绪强于主线，热度不可当建仓窗口", checks, market)
    if side_score >= 75 and side_score >= best_main + 15 and best_main < 65:
        checks.append(f"支线live{side_score}>主线{best_main}")
        return _deny("禁止建仓", "支线脉冲强于主线，不作建仓理由", checks, market)

    size_cap = float(market.get("size_cap") if market else 1.0) or 1.0

    if ready:
        names = "、".join(s["name"] for s in ready)
        # 震荡偏多：即使主线达标也只轻仓
        if size_cap < 1.0:
            return {
                "allow": True,
                "mode": "轻仓可建仓",
                "reason": f"大盘「{market.get('regime')}」+ 主线达标（{names}），仅轻仓",
                "size_factor": size_cap,
                "strict": True,
                "checks": checks + [f"达标 {names}", f"仓位上限×{size_cap}"],
                "market": market,
            }
        return {
            "allow": True,
            "mode": "可建仓",
            "reason": f"大盘「{market.get('regime')}」+ 主线达标：{names}",
            "size_factor": 1.0 * size_cap,
            "strict": True,
            "checks": checks + [f"达标 {names}"],
            "market": market,
        }

    if almost:
        names = "、".join(s["name"] for s in almost)
        checks.append(f"接近但未达标：{names}")
        return _deny(
            "禁止建仓",
            f"主线仅震荡/结构不齐（{names}），严格模式下不开新仓",
            checks,
            market,
        )

    if follow_score >= 80 and best_main < 60:
        checks.append(f"跟风{follow_score}但主线{best_main}")
        return _deny("禁止建仓", "仅跟风高潮、主线未确认：严格禁止跟风先建仓", checks, market)

    return _deny("禁止建仓", "主线未同时满足：强度+板块红盘+涨跌比+龙头站开", checks, market)


def _board_pct(s: dict) -> float | None:
    b = s.get("board") or {}
    return b.get("pct")


def _breadth(s: dict) -> float | None:
    return s.get("breadth")


def _hold_open(s: dict) -> float | None:
    leaders = s.get("leaders") or {}
    return leaders.get("hold_open_ratio")


def _hold_avg(s: dict) -> float | None:
    leaders = s.get("leaders") or {}
    return leaders.get("hold_avg_ratio")


def _main_ready(s: dict, checks: list[str]) -> bool:
    """主线达标：略抬门槛，减少一日脉冲板块红就满规则开仓。"""
    name = s.get("name") or s.get("id")
    live = s.get("live_score") or 0
    label = s.get("label") or ""
    bp = _board_pct(s)
    br = _breadth(s)
    ho = _hold_open(s)
    ha = _hold_avg(s)

    ok = True
    if live < 72:
        ok = False
        checks.append(f"{name} live{live}<72")
    if "偏弱" in label:
        ok = False
        checks.append(f"{name} 标签偏弱")
    if "震荡消化" in label and live < 78:
        ok = False
        checks.append(f"{name} 仍处震荡消化")
    if bp is None or bp < 1.5:
        ok = False
        checks.append(f"{name} 板块涨幅{bp}<1.5%")
    if br is not None and br < 0.72:
        ok = False
        checks.append(f"{name} 涨跌比{br}<0.72")
    if ho is not None and ho < 0.55:
        ok = False
        checks.append(f"{name} 龙头站开比{ho}<0.55")
    if ha is not None and ha < 0.55:
        ok = False
        checks.append(f"{name} 龙头站均比{ha}<0.55")
    return ok


def _main_almost(s: dict) -> bool:
    live = s.get("live_score") or 0
    bp = _board_pct(s)
    return live >= 50 or (bp is not None and bp >= 0.3)


def _assess_flat_build(market: dict[str, Any], checks: list[str]) -> dict[str, Any]:
    """
    扁平建仓窗（v7）：
    - 不看大盘走势门禁（防守/偏空也可扫强势股）
    - 始终 allow=True；买不买只看个股 A/B + 多指标 + 观察确认
    - 大盘仅软调 size_factor（坏市更轻仓），不挡开仓
    """
    regime = market.get("regime") or "未知"
    score = float(market.get("score") or 0)
    checks.append(f"大盘{regime}分{score}（仅参考仓位）")
    cyb = (market.get("indexes") or {}).get("cyb") or {}
    up_streak = int(cyb.get("up_streak") or 0)
    breadth = market.get("watch_breadth")

    # 仓位软档：环境越好仓位越高；坏市仍允许，但砍仓
    size_cap = float(market.get("size_cap") or 0) or 0.0
    if regime == "进攻" and score >= 82 and up_streak >= 2:
        size = 0.7
        tier = "strong"
    elif regime == "进攻":
        size = 0.55
        tier = "normal"
    elif regime == "进攻未确认":
        size = 0.4
        tier = "probe"
    elif regime == "震荡偏多":
        size = 0.35
        tier = "light"
    elif regime in ("震荡偏空", "防守"):
        size = 0.25
        tier = "stock_only"
    else:
        size = 0.3
        tier = "stock_only"

    if size_cap > 0:
        size = min(size, max(size_cap, 0.25))  # 坏市 size_cap=0 时仍保留 floor
    if cyb.get("above_ma5") is False:
        size *= 0.85
        checks.append("创指跌破MA5→仓位略削")
    if breadth is not None and float(breadth) < 0.35:
        size *= 0.85
        checks.append(f"breadth{breadth}偏低→仓位略削")

    size = round(max(0.2, min(size, 0.7)), 2)
    return {
        "allow": True,
        "mode": "强势股可建仓",
        "reason": (
            f"扁平v7：不看大盘门禁（当前「{regime}」仅调仓×{size}）；"
            "有强势个股（A/B+指标+观察）即可买"
        ),
        "size_factor": size,
        "strict": False,
        "flat": True,
        "checks": checks + [f"flat:v7/{tier}"],
        "market": market,
        "offense_tier": tier,
    }


def _deny(mode: str, reason: str, checks: list[str], market: dict | None = None) -> dict[str, Any]:
    return {
        "allow": False,
        "mode": mode,
        "reason": reason,
        "size_factor": 0.0,
        "strict": True,
        "checks": checks[-14:],
        "market": market or {},
    }
