---
name: one-sentence-blog
description: >-
  From one user sentence, drafts a Honoka stage retrospective Markdown post
  and publishes drafts to Juejin/CNBlogs via blog/scripts. Use when the user
  says 一句话发文、一句话发布、发篇博客、发掘金草稿、同步博客园、阶段复盘发文,
  or gives a single-line topic like「把 RAG 发成草稿」.
disable-model-invocation: false
---

# 一句话发布文章

用户**只给一句话**（主题 + 可选平台/正式）时：写稿 → 落盘 → 发**草稿**（默认）。脚本与凭证在仓库 `blog/`。

## 硬规则

1. **少问**：能从那句话 + 仓库 `docs/` / `ROADMAP.md` / 近期改动推断的，不要追问；缺凭证再停。  
2. **默认草稿**：未出现「正式发布 / 公开 / 上线」→ 不加 `--publish`。  
3. **先写后发**：正文先写入 `blog/out/`，再跑脚本。  
4. **只写仓库里做过的**：对照 `docs/` 与代码；禁止编造未实现功能。  
5. **密钥**：只读 `blog/.env`；禁止提交、禁止打印完整 Cookie/密码。  
6. **确认极简**：执行脚本前用**一行**回报：`标题 | 平台 | 草稿/正式`；用户未反对即跑（若本轮已明确「直接发草稿」可不再等）。

## 从一句话解析

| 用户说法里有… | 动作 |
|---------------|------|
| 主题词（RAG / Agent / Mock SSE / Java 后端…） | 选定复盘焦点，读对应 `docs/*.md` |
| 掘金 / 博客园 / 两边 | `--platforms`；默认 `juejin,cnblogs` |
| 正式发布 / 公开 | 加 `--publish` |
| 仅生成 / 先别发 | 只写 `blog/out/`，不跑脚本 |

## 工作流（必须按序）

### 1. 取材

快速读（按需，勿全仓扫）：

- `ROADMAP.md` §八现状  
- 相关：`docs/rag.md` / `docs/agent-playbook.md` / `docs/llm-basics.md` / `docs/backend-ladder.md`  
- 必要时 1～2 个关键源码路径  

### 2. 写稿

结构按 `blog/templates/stage-post.md`。  
输出：`blog/out/<slug>-YYYYMMDD.md`（slug 用英文短横线，如 `rag-hybrid`）。

要求：一句话价值、背景、做了什么、短数据流、路径表、踩坑、下一步；代码用路径引用，不大段粘贴。  
**正文不要写一级 `# 标题`**（标题只走 `--title`），否则博客园/掘金会显示两遍。

### 3. 发布

若无 `blog/.env`：复制 `blog/.env.example`，指引填凭证（见 `blog/references/cookies.md`），**停止发布**。

在仓库根或 `blog/` 下执行（路径按本机仓调整）：

```powershell
cd blog
python scripts/publish.py `
  --env .env `
  --title "标题" `
  --file "out/<slug>-YYYYMMDD.md" `
  --platforms juejin,cnblogs `
  --tags "AI,RAG" `
  --brief "不超过100字的摘要"
```

正式公开时再追加 `--publish`。

### 4. 回报

表格：`平台 | 状态 | 链接或错误摘要`（错误截断，勿泄密）。

## 触发例句

- 「一句话：把混合 RAG 发成掘金博客园草稿」  
- 「把 Agent 工具调用写成博客发出去」  
- 「发篇 Java 后端选型复盘，只要草稿」

## 细节

发布脚本参数与 Cookie 配置见同仓 `blog/SKILL.md`、`blog/references/cookies.md`。
