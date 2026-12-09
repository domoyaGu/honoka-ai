---
name: fanqie-batch-publish
description: >-
  用本仓 tools/fanqie-writer-mcp 把《九州英灵》等本地章节批量上传到番茄作家后台。
  在用户说 番茄批量发布、批量上传章节、fanqie MCP、发番茄 时使用。
---

# 番茄批量发布（fanqie-writer-mcp）

## 硬规则

1. **只发用户自己的书**到用户自己的番茄账号。  
2. **Cookie / CSRF 只放** `tools/fanqie-writer-mcp/auth.json`，禁止提交、禁止打印完整 Cookie。  
3. **默认草稿**：`mode=draft` + 先 `dry_run=true`；用户明确说「提交审核 / 正式发布」才 `mode=publish` 且 `dry_run=false`。  
4. **已发过的章不要重传**：用户说前 N 章已在番茄上 → `range` 从 N+1 起；顺序必须按全局章号升序。  
5. 单批建议 ≤20 章，`interval_ms` ≥ 2000。

## 本仓路径

| 项 | 路径 |
|----|------|
| MCP 服务 | `tools/fanqie-writer-mcp/server.js` |
| 鉴权 | `tools/fanqie-writer-mcp/auth.json`（gitignore） |
| Cursor 配置 | `.cursor/mcp.json` → `fanqie-writer` |
| 九州英灵打包脚本 | `tools/fanqie-publish/prepare-九州英灵.ps1` |
| 打包产出 | `tools/fanqie-publish/九州英灵/`（gitignore） |

## 首次鉴权（用户本机）

1. 浏览器登录 [番茄作家后台](https://fanqienovel.com/main/writer/book-manage)  
2. F12 → Network → 点任意 `/api/author/` 请求  
3. 复制 `Cookie` 与 `x-secsdk-csrf-token` 写入 `auth.json`  
4. 或运行：`node tools/fanqie-writer-mcp/capture-login.mjs`（需 Edge）再 `capture-write-token.mjs`  
5. MCP 工具 `check_auth` 应返回 `auth: ok`

## 九州英灵发布流程

1. 跑打包：  
   `powershell -NoProfile -ExecutionPolicy Bypass -File tools/fanqie-publish/prepare-九州英灵.ps1`
2. MCP：`check_auth` → `list_books` 拿 `book_id` → `list_volumes` / `list_chapters` 确认已发到哪  
3. 先 dry-run：  
   `batch_upload`  
   - `source` = `E:\git\honoka-lite\tools\fanqie-publish\九州英灵`  
   - `book_id` = …  
   - `range` = `3-…`（前两章已发则从 3 起）  
   - `mode` = `draft`  
   - `dry_run` = `true`
4. 用户确认计划后，同参数 `dry_run=false`  
5. 用户再确认后，才可 `mode=publish` 分批提交审核  

多卷时用 `add_volume` 建卷（或网页建），再用 `volume_map` 映射 chapters.json 里的 volume 1/2/3。

《九州英灵》已知分卷（会变，以 `list_volumes` 为准）：
- 卷一 `7709111654079794200` 第一卷：还有救
- 卷二 `7709338286682033177` 第二卷：中原要回来了（已建）

## 工具名

`check_auth` `list_books` `use_book` `list_volumes` `add_volume` `list_chapters` `upload_chapter` `batch_upload` `update_chapter` `preview_html`

### 建卷注意

- `add_volume`：`volume_name` 必填；平台常只允许一个空卷（`-4054`）。
- 多卷流程：卷1有章节 → `add_volume` 建卷2 → 上传卷2 → 再建卷3。
