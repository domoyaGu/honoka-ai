# 行情拉取：东方财富公开接口（仅个人自用，有限流与延迟）
# 第 3 跳 Agent / 模拟盘依赖本模块；坏代理与单节点断开时走备用域名 / 新浪兜底
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable
from urllib.parse import urlencode

import requests

FIELDS = "f2,f3,f4,f5,f6,f7,f8,f12,f14,f15,f16,f17,f18"
BOARD_FIELDS = "f12,f14,f2,f3,f104,f105,f62"
HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://quote.eastmoney.com/",
}

# 系统 HTTP(S)_PROXY 坏掉时会 ProxyError；直连东财
HTTP = requests.Session()
HTTP.trust_env = False
HTTP.headers.update(HEADERS)

# push2 实时节点常有个别被掐；轮询备用域名（优先快节点）
_PUSH2_HOSTS = (
    "82.push2.eastmoney.com",
    "80.push2.eastmoney.com",
    "79.push2.eastmoney.com",
    "push2.eastmoney.com",
)
_PUSH2HIS_HOSTS = (
    "82.push2his.eastmoney.com",
    "80.push2his.eastmoney.com",
    "push2his.eastmoney.com",
)

# 短缓存：页面 5s 一轮会打爆东财；命中缓存后板块/行情接近秒开
_CACHE: dict[str, tuple[float, Any]] = {}
_CACHE_TTL = 8.0


def _cache_get(key: str) -> Any | None:
    hit = _CACHE.get(key)
    if not hit:
        return None
    ts, val = hit
    if time.time() - ts > _CACHE_TTL:
        return None
    return val


def _cache_set(key: str, val: Any) -> Any:
    _CACHE[key] = (time.time(), val)
    return val


def _cached(key: str, factory: Callable[[], Any]) -> Any:
    hit = _cache_get(key)
    if hit is not None:
        return hit
    return _cache_set(key, factory())


def _num(value: Any, default: float = 0.0) -> float:
    """东方财富盘前/停牌常返回 '-'、''、None，不能直接 float。"""
    if value is None or value == "":
        return default
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip().replace(",", "")
    if s in {"-", "--", "—", "None", "null", "NaN"}:
        return default
    try:
        return float(s)
    except ValueError:
        return default


def _int(value: Any, default: int = 0) -> int:
    return int(_num(value, float(default)))


def to_secid(code: str) -> str:
    code = code.strip()
    if code.startswith(("sh", "sz", "SH", "SZ")):
        market, num = code[:2].lower(), code[2:]
        return f"{1 if market == 'sh' else 0}.{num}"
    if code.startswith(("6", "5", "9")):  # 沪市常见
        return f"1.{code}"
    return f"0.{code}"


def _em_get_json(path: str, params: dict | None, hosts: tuple[str, ...], timeout: float = 5) -> dict:
    """多域名重试拉东财 JSON；单节点超时要短，避免页面卡死。"""
    last: Exception | None = None
    q = f"?{urlencode(params)}" if params else ""
    for host in hosts:
        url = f"https://{host}{path}{q}"
        try:
            resp = HTTP.get(url, timeout=timeout)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            last = e
            continue
    assert last is not None
    raise last


def _parse_quote_row(row: dict) -> dict[str, Any]:
    code = str(row.get("f12", ""))
    vol_hand = _num(row.get("f5"))  # 手
    amount = _num(row.get("f6"))  # 元
    avg = None
    if vol_hand > 0 and amount > 0:
        avg = round(amount / (vol_hand * 100), 3)
    return {
        "code": code,
        "name": row.get("f14") or code,
        "price": _num(row.get("f2")),
        "pct": _num(row.get("f3")),
        "change": _num(row.get("f4")),
        "high": _num(row.get("f15")),
        "low": _num(row.get("f16")),
        "open": _num(row.get("f17")),
        "preclose": _num(row.get("f18")),
        "amplitude": _num(row.get("f7")),
        "turnover": _num(row.get("f8")),
        "avg": avg,
        "amount_yi": round(amount / 1e8, 2),
    }


def _sina_symbol(code: str) -> str:
    code = code.strip()
    if code.startswith(("sh", "sz")):
        return code.lower()
    if code.startswith(("SH", "SZ")):
        return code.lower()
    return ("sh" if code.startswith(("6", "5", "9")) else "sz") + code


def _fetch_quotes_sina(codes: list[str]) -> dict[str, dict[str, Any]]:
    """新浪实时行情兜底（东财 ulist 全挂时）。"""
    if not codes:
        return {}
    symbols = ",".join(_sina_symbol(c) for c in codes)
    url = f"https://hq.sinajs.cn/list={symbols}"
    try:
        resp = HTTP.get(
            url,
            headers={"Referer": "https://finance.sina.com.cn", "User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        resp.raise_for_status()
        # 新浪常用 gbk
        text = resp.content.decode("gbk", errors="ignore")
    except Exception:
        return {}
    out: dict[str, dict[str, Any]] = {}
    for line in text.splitlines():
        if "hq_str_" not in line or '=""' in line or '="' not in line:
            continue
        try:
            left, right = line.split("=", 1)
            sym = left.split("hq_str_")[-1].strip()
            payload = right.strip().strip(";").strip('"')
            parts = payload.split(",")
            if len(parts) < 32:
                continue
            code = sym[2:]
            name = parts[0]
            open_ = _num(parts[1])
            preclose = _num(parts[2])
            price = _num(parts[3])
            high = _num(parts[4])
            low = _num(parts[5])
            vol = _num(parts[8])  # 股
            amount = _num(parts[9])  # 元
            # 休市时常现价=0，用昨收占位，避免 pct=-100 误杀信号
            if price <= 0 and preclose > 0:
                price = preclose
            pct = round((price / preclose - 1) * 100, 2) if preclose > 0 else 0.0
            avg = round(amount / vol, 3) if vol > 0 and amount > 0 else None
            out[code] = {
                "code": code,
                "name": name,
                "price": price,
                "pct": pct,
                "change": round(price - preclose, 3),
                "high": high,
                "low": low,
                "open": open_,
                "preclose": preclose,
                "amplitude": round((high - low) / preclose * 100, 2) if preclose > 0 else 0.0,
                "turnover": 0.0,
                "avg": avg,
                "amount_yi": round(amount / 1e8, 2),
                "source": "sina",
            }
        except Exception:
            continue
    return out


def fetch_quotes(codes: list[str]) -> dict[str, dict[str, Any]]:
    if not codes:
        return {}
    key = "quotes:" + ",".join(sorted({c.strip() for c in codes if c}))
    hit = _cache_get(key)
    if isinstance(hit, dict):
        return hit

    def _load() -> dict[str, dict[str, Any]]:
        secids = ",".join(to_secid(c) for c in codes)
        try:
            data = _em_get_json(
                "/api/qt/ulist.np/get",
                {"fltt": 2, "fields": FIELDS, "secids": secids},
                _PUSH2_HOSTS,
                timeout=5,
            )
            rows = (data.get("data") or {}).get("diff") or []
            out: dict[str, dict[str, Any]] = {}
            for row in rows:
                item = _parse_quote_row(row)
                out[item["code"]] = item
            if out:
                return out
        except Exception:
            pass
        return _fetch_quotes_sina(codes)

    return _cached(key, _load)


def _parse_board_row(row: dict) -> dict[str, Any]:
    return {
        "code": str(row.get("f12") or ""),
        "name": row.get("f14") or "",
        "price": _num(row.get("f2")),
        "pct": _num(row.get("f3")),
        "up_count": _int(row.get("f104")),
        "down_count": _int(row.get("f105")),
        "net_inflow": _num(row.get("f62")),  # 约为主力净流入，单位元
    }


def _fetch_one_board(code: str) -> dict[str, Any] | None:
    """单板块快照：stock/get 秒级，避免扫全市场 clist。"""
    code = code.upper()
    try:
        data = _em_get_json(
            "/api/qt/stock/get",
            {
                "secid": f"90.{code}",
                "fltt": 2,
                "fields": "f57,f58,f43,f169,f170,f104,f105,f62",
            },
            _PUSH2_HOSTS,
            timeout=4,
        )
        row = data.get("data") or {}
        if not row:
            return None
        return {
            "code": str(row.get("f57") or code),
            "name": row.get("f58") or code,
            "price": _num(row.get("f43")),
            "pct": _num(row.get("f170")),
            "up_count": _int(row.get("f104")),
            "down_count": _int(row.get("f105")),
            "net_inflow": _num(row.get("f62")),
        }
    except Exception:
        return None


def fetch_board_map(board_codes: list[str]) -> dict[str, dict[str, Any]]:
    """按 BK 代码取概念/行业板块快照（并行单查，不再翻页扫全表）。"""
    want = sorted({c.upper() for c in board_codes if c})
    if not want:
        return {}
    key = "boards:" + ",".join(want)
    hit = _cache_get(key)
    if isinstance(hit, dict):
        return hit

    found: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=min(12, len(want))) as ex:
        futs = {ex.submit(_fetch_one_board, code): code for code in want}
        for fut in as_completed(futs):
            item = fut.result()
            if item and item.get("code"):
                found[str(item["code"]).upper()] = item
    return _cache_set(key, found)


def fetch_concept_hot(limit: int = 20) -> list[dict[str, Any]]:
    """概念涨幅榜（今日热度，不等于月主线）。失败返回空列表。"""
    key = f"hot:{limit}"
    hit = _cache_get(key)
    if isinstance(hit, list):
        return hit

    def _load() -> list[dict[str, Any]]:
        try:
            data = _em_get_json(
                "/api/qt/clist/get",
                {
                    "pn": 1,
                    "pz": limit,
                    "po": 1,
                    "np": 1,
                    "fltt": 2,
                    "invt": 2,
                    "fid": "f3",
                    "fs": "m:90+t:3",
                    "fields": BOARD_FIELDS,
                },
                _PUSH2_HOSTS,
                timeout=5,
            )
            rows = (data.get("data") or {}).get("diff") or []
            return [_parse_board_row(row) for row in rows]
        except Exception:
            return []

    return _cached(key, _load)


def fetch_index_bars(secid: str, limit: int = 20) -> list[dict[str, Any]]:
    """指数日K：date,open,close,high,low,pct,amount。盘中最后一根会随行情更新。"""
    key = f"idxbars:{secid}:{limit}"
    hit = _cache_get(key)
    if isinstance(hit, list):
        return hit

    def _load() -> list[dict[str, Any]]:
        try:
            data = _em_get_json(
                "/api/qt/stock/kline/get",
                {
                    "secid": secid,
                    "fields1": "f1,f2,f3,f4,f5,f6",
                    "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
                    "klt": 101,
                    "fqt": 1,
                    "end": "20500101",
                    "lmt": limit,
                },
                _PUSH2HIS_HOSTS,
                timeout=5,
            )
            lines = (data.get("data") or {}).get("klines") or []
            out: list[dict[str, Any]] = []
            for line in lines:
                parts = str(line).split(",")
                if len(parts) < 11:
                    continue
                out.append(
                    {
                        "date": parts[0],
                        "open": _num(parts[1]),
                        "close": _num(parts[2]),
                        "high": _num(parts[3]),
                        "low": _num(parts[4]),
                        "pct": _num(parts[8]),
                        "amount": _num(parts[6]),
                    }
                )
            if out:
                return out
        except Exception:
            pass
        return _fetch_index_bars_sina(secid, limit)

    return _cached(key, _load)


def _fetch_index_bars_sina(secid: str, limit: int = 20) -> list[dict[str, Any]]:
    """新浪指数日K兜底。"""
    sina_map = {
        "1.000001": "sh000001",
        "0.399001": "sz399001",
        "0.399006": "sz399006",
    }
    symbol = sina_map.get(secid)
    if not symbol:
        return []
    url = "https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData"
    try:
        resp = HTTP.get(
            url,
            params={"symbol": symbol, "scale": 240, "ma": "no", "datalen": max(limit, 30)},
            timeout=12,
        )
        resp.raise_for_status()
        rows = resp.json() or []
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    prev = None
    for r in rows[-limit:]:
        close = _num(r.get("close"))
        open_ = _num(r.get("open"))
        high = _num(r.get("high"))
        low = _num(r.get("low"))
        pct = round((close / prev - 1) * 100, 2) if prev and prev > 0 else 0.0
        out.append(
            {
                "date": str(r.get("day")),
                "open": open_,
                "close": close,
                "high": high,
                "low": low,
                "pct": pct,
                "amount": 0.0,
            }
        )
        prev = close
    return out


def fetch_market_indexes() -> dict[str, dict[str, Any]]:
    """上证/深成/创指日K，供大盘环境判定。"""
    key = "market_indexes"
    hit = _cache_get(key)
    if isinstance(hit, dict) and hit:
        return hit
    meta = [
        ("sh", "上证", "1.000001"),
        ("sz", "深成", "0.399001"),
        ("cyb", "创指", "0.399006"),
    ]
    out: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {
            ex.submit(fetch_index_bars, secid, 20): (k, name, secid) for k, name, secid in meta
        }
        for fut in as_completed(futs):
            k, name, secid = futs[fut]
            bars = fut.result()
            out[k] = {"name": name, "secid": secid, "bars": bars}
    return _cache_set(key, out)
