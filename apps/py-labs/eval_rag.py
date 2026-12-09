#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
黄金问评测（第 2 跳优先 3）

对 fixtures/golden-questions.json 逐条调 GET /rag/search，
看命中文本里是否覆盖 expect_keywords；打印通过率。

用法（先起 api-java）：
  python apps/py-labs/eval_rag.py
  python apps/py-labs/eval_rag.py --base http://127.0.0.1:8788 --mode hybrid
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "fixtures" / "golden-questions.json"


def fetch_search(base: str, q: str, mode: str, k: int) -> dict:
    qs = urllib.parse.urlencode({"q": q, "mode": mode, "k": k})
    url = f"{base.rstrip('/')}/rag/search?{qs}"
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if body.get("code") not in (200, None) and "data" not in body:
        raise RuntimeError(f"API 失败: {body}")
    return body.get("data") or body


def haystack(data: dict) -> str:
    parts: list[str] = []
    for c in data.get("citations") or []:
        parts.append(str(c.get("snippet") or ""))
        parts.append(str(c.get("docName") or ""))
    parts.append(str(data.get("promptPreview") or ""))
    return "\n".join(parts).lower()


def main() -> int:
    parser = argparse.ArgumentParser(description="Honoka RAG 黄金问评测")
    parser.add_argument(
        "--base",
        default=os.environ.get("HONOKA_API_BASE", "http://127.0.0.1:8788"),
    )
    parser.add_argument("--mode", default="hybrid", choices=["keyword", "vector", "hybrid"])
    parser.add_argument("--k", type=int, default=4)
    args = parser.parse_args()

    if not FIXTURE.is_file():
        print(f"缺少 fixtures: {FIXTURE}", file=sys.stderr)
        return 2

    questions = json.loads(FIXTURE.read_text(encoding="utf-8"))
    passed = 0
    print(f"base={args.base} mode={args.mode} k={args.k}")
    print("-" * 60)

    for item in questions:
        qid = item.get("id", "?")
        question = item.get("question", "")
        expect = [str(x).lower() for x in (item.get("expect_keywords") or [])]
        try:
            data = fetch_search(args.base, question, args.mode, args.k)
            text = haystack(data)
            missing = [kw for kw in expect if kw not in text]
            ok = len(missing) == 0
            if ok:
                passed += 1
            mark = "PASS" if ok else "FAIL"
            print(f"[{mark}] {qid}: {question}")
            if not ok:
                print(f"       missing={missing}")
            else:
                cites = data.get("citations") or []
                print(f"       hits={len(cites)}")
        except urllib.error.URLError as e:
            print(f"[ERR ] {qid}: 连不上 API — {e}")
            print("       请先 npm run dev:api-java")
            return 1
        except Exception as e:
            print(f"[ERR ] {qid}: {e}")

    total = len(questions)
    print("-" * 60)
    print(f"结果: {passed}/{total} 通过")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
