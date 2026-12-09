# 大盘环境：连续性 + 均线结构 + 短线展望（状态机，不是预测准星）
# 层级：防守/偏空 → 禁止建仓；震荡偏多 → 轻仓；进攻 → 才允许主线满规则建仓
from __future__ import annotations

from typing import Any


INDEX_META = [
    {"key": "sh", "name": "上证", "secid": "1.000001"},
    {"key": "sz", "name": "深成", "secid": "0.399001"},
    {"key": "cyb", "name": "创指", "secid": "0.399006"},
]


def assess_market_regime(index_map: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """
    index_map: key -> {bars:[{date,open,close,high,low,pct,amount}], quote?: live}
    以创指为主、深成为辅、上证托底。
    """
    cyb = index_map.get("cyb") or {}
    sz = index_map.get("sz") or {}
    sh = index_map.get("sh") or {}

    cyb_s = _score_index(cyb, weight_name="创指")
    sz_s = _score_index(sz, weight_name="深成")
    sh_s = _score_index(sh, weight_name="上证")

    # 综合：创指 50% + 深成 30% + 上证 20%
    parts = []
    score = 0.0
    if cyb_s:
        score += cyb_s["score"] * 0.5
        parts.append(cyb_s)
    if sz_s:
        score += sz_s["score"] * 0.3
        parts.append(sz_s)
    if sh_s:
        score += sh_s["score"] * 0.2
        parts.append(sh_s)

    checks = []
    for p in parts:
        checks.extend(p.get("checks") or [])

    # 一票否决：创指连续走坏
    hard_deny = False
    if cyb_s:
        if cyb_s.get("down_streak", 0) >= 3:
            hard_deny = True
            checks.append("创指连跌≥3日")
        if cyb_s.get("ret5", 0) <= -5:
            hard_deny = True
            checks.append(f"创指5日跌幅{cyb_s['ret5']}%")
        if cyb_s.get("below_ma10") and cyb_s.get("ma_bear") and cyb_s.get("down_streak", 0) >= 2:
            hard_deny = True
            checks.append("创指跌破MA10且均线空头+连跌")

    if hard_deny or score < 35:
        regime = "防守"
        allow_build = False
        size_cap = 0.0
        bias = "向下"
        outlook = "大盘连续性偏坏，短线优先进防守：空仓或只减不加；即使主线日内红也不新建仓"
    elif score < 55:
        regime = "震荡偏空"
        allow_build = False
        size_cap = 0.0
        bias = "偏下"
        outlook = "大盘未形成连续性修复，未来1～2日更可能继续消化；等指数重新站回MA5且不再连阴"
    elif score < 70:
        regime = "震荡偏多"
        allow_build = True
        size_cap = 0.45
        bias = "中性偏上"
        outlook = "大盘有修复但未确认主升，只允许轻仓；需主线极强且个股买点干净"
    else:
        # 防「一日反抽」假进攻：创指需连阳≥2，或已站稳双均且5日收益够正
        cyb_confirmed = False
        if cyb_s:
            cyb_confirmed = cyb_s.get("up_streak", 0) >= 2 or (
                cyb_s.get("above_ma5")
                and cyb_s.get("above_ma10")
                and float(cyb_s.get("ret5") or 0) >= 1.5
                and int(cyb_s.get("down_streak") or 0) == 0
            )
        if cyb_confirmed:
            regime = "进攻"
            allow_build = True
            size_cap = 1.0
            bias = "向上"
            outlook = "指数连续性与均线结构偏多，允许按主线规则正常建仓；仍要防冲高回落日内结构破坏"
        else:
            # 分数够高但缺连续性 → 当作轻仓试探，避免满仓隔夜被一日脉冲打脸
            regime = "进攻未确认"
            allow_build = True
            size_cap = 0.4
            bias = "中性偏上"
            checks.append("创指一日反抽未确认连续性→轻仓试探")
            outlook = "指数一日反抽未确认连续性，只允许轻仓试探；防脉冲假突破隔夜止损"

    return {
        "regime": regime,
        "allow_build": allow_build,
        "size_cap": size_cap,
        "bias": bias,
        "outlook": outlook,
        "score": round(score, 1),
        "checks": checks[-14:],
        "indexes": {
            "cyb": _public_index(cyb_s, cyb),
            "sz": _public_index(sz_s, sz),
            "sh": _public_index(sh_s, sh),
        },
    }


def _public_index(summary: dict | None, raw: dict) -> dict:
    if not summary:
        return {"ok": False}
    bars = raw.get("bars") or []
    last = bars[-1] if bars else {}
    return {
        "ok": True,
        "name": summary.get("name"),
        "close": last.get("close"),
        "pct": last.get("pct"),
        "ret5": summary.get("ret5"),
        "down_streak": summary.get("down_streak"),
        "up_streak": summary.get("up_streak"),
        "ma5": summary.get("ma5"),
        "ma10": summary.get("ma10"),
        "above_ma5": summary.get("above_ma5"),
        "above_ma10": summary.get("above_ma10"),
        "score": summary.get("score"),
    }


def _score_index(payload: dict[str, Any], weight_name: str) -> dict[str, Any] | None:
    bars = payload.get("bars") or []
    if len(bars) < 10:
        return None

    closes = [b["close"] for b in bars]
    pcts = [b["pct"] for b in bars]
    last = bars[-1]
    ma5 = sum(closes[-5:]) / 5
    ma10 = sum(closes[-10:]) / 10
    ret5 = round((closes[-1] / closes[-6] - 1) * 100, 2) if closes[-6] else 0.0

    down_streak = 0
    for p in reversed(pcts):
        if p < 0:
            down_streak += 1
        else:
            break

    up_streak = 0
    for p in reversed(pcts):
        if p > 0:
            up_streak += 1
        else:
            break

    above_ma5 = last["close"] >= ma5
    above_ma10 = last["close"] >= ma10
    ma_bull = ma5 >= ma10
    ma_bear = ma5 < ma10

    # 今日结构（用当日K的开高低，盘中K会更新）
    hold_open = last["close"] >= last["open"] * 0.999
    mid = (last["high"] + last["low"]) / 2 if last["high"] != last["low"] else last["close"]
    upper_half = last["close"] >= mid

    score = 50
    checks: list[str] = []

    if above_ma5:
        score += 10
    else:
        score -= 12
        checks.append(f"{weight_name}跌破MA5")
    if above_ma10:
        score += 8
    else:
        score -= 10
        checks.append(f"{weight_name}跌破MA10")
    if ma_bull:
        score += 8
    elif ma_bear:
        score -= 8
        checks.append(f"{weight_name}MA5<MA10空头")

    if ret5 >= 3:
        score += 10
    elif ret5 >= 1:
        score += 4
    elif ret5 <= -4:
        score -= 16
        checks.append(f"{weight_name}5日{ret5}%")
    elif ret5 <= -2:
        score -= 8

    if down_streak >= 3:
        score -= 18
        checks.append(f"{weight_name}连跌{down_streak}日")
    elif down_streak == 2:
        score -= 10
        checks.append(f"{weight_name}连跌2日")
    elif up_streak >= 2:
        score += 8

    if hold_open and upper_half and last["pct"] >= 0:
        score += 6
    elif not hold_open and last["pct"] < 0:
        score -= 6
        checks.append(f"{weight_name}今日破开收弱")

    # 量能：近5日额 vs 前5日（简化）
    amts = [b.get("amount") or 0 for b in bars]
    if len(amts) >= 10:
        recent = sum(amts[-5:]) / 5
        prev = sum(amts[-10:-5]) / 5
        if prev > 0 and recent < prev * 0.75 and ret5 < 0:
            score -= 5
            checks.append(f"{weight_name}缩量下跌")
        if prev > 0 and recent > prev * 1.15 and ret5 > 0:
            score += 4

    score = max(0, min(100, score))
    return {
        "name": weight_name,
        "score": score,
        "ret5": ret5,
        "down_streak": down_streak,
        "up_streak": up_streak,
        "ma5": round(ma5, 2),
        "ma10": round(ma10, 2),
        "above_ma5": above_ma5,
        "above_ma10": above_ma10,
        "ma_bull": ma_bull,
        "ma_bear": ma_bear,
        "below_ma10": not above_ma10,
        "checks": checks,
    }
