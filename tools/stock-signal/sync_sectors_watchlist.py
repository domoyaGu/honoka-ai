# 按 sectors.json 拉成分，每板取成交额前 1～2 只写入 leaders + watchlist
# 扁平模式：无主线标签，tags=[板块名]
from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path

from eastmoney import HTTP, _num

ROOT = Path(__file__).resolve().parent
SECTORS_PATH = ROOT / "sectors.json"
WATCHLIST_PATH = ROOT / "watchlist.json"


def fetch_board_top(board: str, n: int = 2) -> list[dict]:
    """板块成分按成交额降序取前 n（跳过 ST）。"""
    url = "https://push2.eastmoney.com/api/qt/clist/get"
    params = {
        "pn": 1,
        "pz": 50,
        "po": 1,
        "np": 1,
        "fltt": 2,
        "invt": 2,
        "fid": "f6",  # 成交额
        "fs": f"b:{board}",
        "fields": "f12,f14,f2,f3,f6",
    }
    try:
        resp = HTTP.get(url, params=params, timeout=12)
        resp.raise_for_status()
        rows = (resp.json().get("data") or {}).get("diff") or []
    except Exception as e:
        print(f"  ! {board} fetch fail: {e}")
        return []
    out = []
    for row in rows:
        code = str(row.get("f12") or "")
        name = str(row.get("f14") or code)
        if not code or "ST" in name.upper():
            continue
        out.append(
            {
                "code": code,
                "name": name,
                "price": _num(row.get("f2")),
                "pct": _num(row.get("f3")),
                "amount": _num(row.get("f6")),
            }
        )
        if len(out) >= n:
            break
    return out


def main() -> None:
    cfg = json.loads(SECTORS_PATH.read_text(encoding="utf-8"))
    sectors = cfg.get("sectors") or []
    watch: dict[str, dict] = {}

    for s in sectors:
        bid = s.get("board")
        name = s.get("name") or s.get("id")
        if not bid:
            continue
        tops = fetch_board_top(bid, 2)
        print(f"{name} {bid}: {[t['name'] for t in tops] or '(无成分/代码失效)'}")
        if not tops:
            s["leaders"] = []
            s["month_role"] = "观察"
            s["notes"] = (s.get("notes") or "") + "｜同步时无成分，请核对 board 代码"
            time.sleep(0.08)
            continue
        s["leaders"] = [t["code"] for t in tops]
        s["month_role"] = "观察"  # 一视同仁，无主线层级
        for t in tops:
            code = t["code"]
            if code in watch:
                # 多板块命中：合并板块名到 tags
                tags = watch[code].setdefault("tags", [])
                if name not in tags:
                    tags.append(name)
                continue
            watch[code] = {
                "code": code,
                "name": t["name"],
                "tags": [name],
                "flat_equal": True,
                "priority": 5,
                "notes": f"{name}板块样本（成交额靠前）；扁平一视同仁，无主线加成",
                "disabled": False,
            }
        time.sleep(0.08)

    cfg["month"] = datetime.now().strftime("%Y-%m")
    cfg["thesis"] = (
        "扁平 v7：不看大盘门禁；强势个股（A/B+指标+观察）可直接买；"
        "大盘仅软调仓位。"
    )
    cfg["mode"] = "flat"
    SECTORS_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    stocks = list(watch.values())
    stocks.sort(key=lambda x: (x["tags"][0] if x.get("tags") else "", x["code"]))
    payload = {
        "updated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "mode": "flat",
        "stocks": stocks,
    }
    WATCHLIST_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"sectors={len(sectors)} watchlist={len(stocks)} → {WATCHLIST_PATH.name}")


if __name__ == "__main__":
    main()
