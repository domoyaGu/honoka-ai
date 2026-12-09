#!/usr/bin/env node
/** 建卷：node add-volume.mjs --book <id> --name "第三卷：北关要亮" */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const BASE = "https://fanqienovel.com";
const auth = JSON.parse(fs.readFileSync(path.join(ROOT, "auth.json"), "utf8"));
const UA =
  "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0";

function argOf(name, dflt = "") {
  const i = process.argv.indexOf("--" + name);
  return i >= 0 && process.argv[i + 1] && !process.argv[i + 1].startsWith("--")
    ? process.argv[i + 1]
    : dflt;
}

const BOOK = argOf("book");
const NAME = argOf("name");
if (!BOOK || !NAME) {
  console.error("用法：node add-volume.mjs --book <book_id> --name \"第三卷：北关要亮\"");
  process.exit(2);
}

async function apiPost(apiPath, params) {
  const flat = { aid: "2503", app_name: "muye_novel" };
  for (const [k, v] of Object.entries(params)) if (v != null) flat[k] = String(v);
  const res = await fetch(BASE + apiPath, {
    method: "POST",
    headers: {
      Cookie: auth.cookie,
      "User-Agent": UA,
      Accept: "application/json, text/plain, */*",
      "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
      Origin: BASE,
      Referer: `${BASE}/main/writer/book-manage`,
      "sec-ch-ua": '"Not/A)Brand";v="8", "Chromium";v="126", "Microsoft Edge";v="126"',
      "sec-ch-ua-mobile": "?0",
      "sec-ch-ua-platform": '"Windows"',
      "sec-fetch-dest": "empty",
      "sec-fetch-mode": "cors",
      "sec-fetch-site": "same-origin",
      ...(auth.csrfToken ? { "x-secsdk-csrf-token": auth.csrfToken } : {}),
    },
    body: new URLSearchParams(flat).toString(),
    signal: AbortSignal.timeout(30000),
  });
  const j = await res.json();
  if (j.code !== 0 && j.code !== "0") {
    throw new Error(`${j.message || j.msg} (code=${j.code})`);
  }
  return j.data;
}

async function apiGet(apiPath, params) {
  const q = new URLSearchParams({ aid: "2503", app_name: "muye_novel", ...params });
  const res = await fetch(`${BASE}${apiPath}?${q}`, {
    headers: {
      Cookie: auth.cookie,
      "User-Agent": UA,
      Accept: "application/json, text/plain, */*",
      Referer: `${BASE}/main/writer/book-manage`,
      ...(auth.csrfToken ? { "x-secsdk-csrf-token": auth.csrfToken } : {}),
    },
    signal: AbortSignal.timeout(30000),
  });
  const j = await res.json();
  if (j.code !== 0 && j.code !== "0") {
    throw new Error(`${j.message || j.msg} (code=${j.code})`);
  }
  return j.data;
}

const list = await apiGet("/api/author/volume/volume_list/v1", { book_id: BOOK });
const vols = list?.volume_list || list?.list || list || [];
console.log("现有分卷：");
for (const v of vols) {
  console.log(`  ${v.volume_id || v.id} | ${v.volume_name || v.name}`);
}

const data = await apiPost("/api/author/volume/add_volume/v0", {
  book_id: BOOK,
  volume_name: NAME,
});
const id = data?.volume_id ?? data?.id ?? data?.volume?.volume_id ?? "";
console.log("新建：", id || JSON.stringify(data), NAME);
