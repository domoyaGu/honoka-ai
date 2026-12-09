#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const BASE = "https://fanqienovel.com";
const auth = JSON.parse(fs.readFileSync(path.join(ROOT, "auth.json"), "utf8"));
const BOOK = "7709111651575811096";
const UA =
  "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0";

async function apiGet(apiPath, params) {
  const q = new URLSearchParams({ aid: "2503", app_name: "muye_novel", ...params });
  const res = await fetch(`${BASE}${apiPath}?${q}`, {
    headers: {
      Cookie: auth.cookie,
      "User-Agent": UA,
      Accept: "application/json",
      Referer: `${BASE}/main/writer/book-manage`,
      ...(auth.csrfToken ? { "x-secsdk-csrf-token": auth.csrfToken } : {}),
    },
  });
  return res.json();
}

const vols = await apiGet("/api/author/volume/volume_list/v1", { book_id: BOOK });
const list = vols.data?.volume_list || [];
for (const v of list) {
  console.log(`\n== ${v.volume_name} (${v.volume_id}) items=${v.item_count} ==`);
  for (const status of ["0", "1", "2", "3"]) {
    const j = await apiGet("/api/author/chapter/chapter_list/v1", {
      book_id: BOOK,
      volume_id: v.volume_id,
      page_index: "0",
      page_count: "100",
      status,
      must_have_correction_feedback: "0",
      need_correction_feedback_num: "1",
      sort: "",
    });
    const arr = j.data?.article_list || j.data?.chapter_list || j.data?.list || [];
    if (!arr.length) continue;
    console.log(`  status=${status} count=${arr.length}`);
    for (const c of arr) {
      console.log(`    ${c.item_id || c.id} | ${c.title || c.article_title} | display=${c.display}`);
    }
  }
}
