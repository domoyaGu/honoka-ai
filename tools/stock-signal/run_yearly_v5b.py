# 扁平 v5b：按自然年分别回测，汇总每年收益
from __future__ import annotations

import json
from pathlib import Path

import backtest_july as bt

OUT = Path(__file__).resolve().parent / "output"
YEARS = list(range(2012, 2027))


def main() -> None:
    rows = []
    # K线统一用长区间缓存，避免按年 beg/end 拉空；回测日历仍按自然年切
    DATA_HIST = "20111122"
    DATA_END = "20261111"
    for y in YEARS:
        beg = f"{y}-01-01"
        end = "2026-11-11" if y == 2026 else f"{y}-12-31"
        tag = f"v5b_{y}"
        print(f"\n======== YEAR {y} {beg} -> {end} ========")
        bt.configure(beg=beg, end=end, tag=tag, flat=True)
        bt.HIST_BEG = DATA_HIST
        bt.RANGE_END = DATA_END
        summary = bt.run()
        if not summary:
            rows.append(
                {
                    "year": y,
                    "period": f"{beg} ~ {end}",
                    "sessions": 0,
                    "final_equity": bt.pt.INITIAL_CASH,
                    "total_return_pct": 0.0,
                    "max_drawdown_pct": 0.0,
                    "buy_count": 0,
                    "sell_count": 0,
                    "win_rate_pct": 0.0,
                    "realized_pnl": 0.0,
                }
            )
            continue
        rows.append(
            {
                "year": y,
                "period": summary.get("period"),
                "sessions": summary.get("sessions"),
                "final_equity": summary.get("final_equity"),
                "total_return_pct": summary.get("total_return_pct"),
                "max_drawdown_pct": summary.get("max_drawdown_pct"),
                "buy_count": summary.get("buy_count"),
                "sell_count": summary.get("sell_count"),
                "win_rate_pct": summary.get("win_rate_pct"),
                "realized_pnl": summary.get("realized_pnl"),
            }
        )

    md = [
        "# 扁平 v5b 分年回测",
        "",
        "| 年 | 收益% | 期末权益 | 最大回撤% | 买/卖 | 胜率% | 交易日 |",
        "|--|--|--|--|--|--|--|",
    ]
    for r in rows:
        md.append(
            f"| {r['year']} | {r['total_return_pct']:+.2f} | {r['final_equity']:.0f} | "
            f"{r['max_drawdown_pct']:.2f} | {r['buy_count']}/{r['sell_count']} | "
            f"{r['win_rate_pct']:.1f} | {r['sessions']} |"
        )
    md.append("")
    path = OUT / "v5b_yearly_returns.md"
    path.write_text("\n".join(md), encoding="utf-8")
    (OUT / "v5b_yearly_returns.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("\n==== YEARLY RETURNS ====")
    for r in rows:
        print(
            f"{r['year']}: {r['total_return_pct']:+.2f}%  "
            f"eq={r['final_equity']:.0f}  dd={r['max_drawdown_pct']:.2f}%  "
            f"trades={r['buy_count']}/{r['sell_count']}"
        )
    print("wrote", path)


if __name__ == "__main__":
    main()
