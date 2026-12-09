#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const BASE = "https://fanqienovel.com";
const auth = JSON.parse(fs.readFileSync(path.join(ROOT, "auth.json"), "utf8"));
const UA =
  "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0";
const SOURCE = "E:\\git\\honoka-lite\\tools\\fanqie-publish\\九州英灵";
const BOOK = "7709111651575811096";
const VOL3 = { id: "7709416095643356222", name: "第三卷：北关要亮" };

function escapeHtml(s) {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
function textToHtml(text) {
  return String(text ?? "")
    .trim()
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter((l) => l)
    .map((p) => `<p>${escapeHtml(p)}</p>`)
    .join("");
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
  return res.json();
}

const jobs = [
  { n: 30, file: "0030.txt", title: "第30章 点名李牧定心" },
  { n: 31, file: "0031.txt", title: "第31章 关外那串蹄印" },
  { n: 35, file: "0035.txt", title: "第35章 北关对位" },
];

const mode = process.argv.includes("--publish") ? 1 : 0;

for (const job of jobs) {
  const raw = fs.readFileSync(path.join(SOURCE, "chapters", job.file), "utf8");
  const html = textToHtml(raw);
  const draft = await apiPost("/api/author/article/new_article/v0/", {
    book_id: BOOK,
    need_reuse: 0,
  });
  const itemId = draft?.data?.item_id || draft?.item_id;
  if (!itemId) {
    console.log(job.n, "draft fail", JSON.stringify(draft).slice(0, 200));
    continue;
  }
  const pub = await apiPost("/api/author/publish_article/v0/", {
    item_id: itemId,
    book_id: BOOK,
    title: job.title,
    content: html,
    volume_id: VOL3.id,
    volume_name: VOL3.name,
    publish_status: mode,
    need_pay: 0,
    use_ai: 1,
    device_platform: "pc",
    speak_type: 0,
    timer_status: 0,
    timer_time: 0,
    timer_chapter_preview: "[]",
    has_chapter_ad: "false",
    chapter_ad_types: "",
    TerminalType: "web",
    SoftType: "web",
    OperateType: "publish",
  });
  console.log(
    job.n,
    job.title,
    pub.code === 0 || pub.code === "0" ? "OK " + itemId : `FAIL ${pub.code} ${pub.message || pub.msg}`,
  );
  await new Promise((r) => setTimeout(r, 2000));
}
