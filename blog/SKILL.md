---
name: stage-blog-publish
description: >-
  Generates a stage retrospective blog post from Honoka docs/code, then
  publishes drafts to Juejin and CNBlogs via blog/scripts. Primary UX is
  one-sentence publish. Use when 一句话发文、发博客、发掘金、同步博客园、
  阶段复盘发文、生成并发布. Prefer also loading .cursor/skills/one-sentence-blog.
---

# Stage Blog Publish（一句话发文）

把某一阶段成果写成技术博客，并**尝试**发到掘金 / 博客园（**默认草稿**）。

详细「一句话」工作流以仓库技能为准：`.cursor/skills/one-sentence-blog/SKILL.md`。  
本文件保留平台与脚本约定，供对照。

## 硬规则

1. **先写后发**：Markdown 先落到 `blog/out/`，再调脚本。  
2. **默认草稿**：除非用户明确「正式发布 / 公开」，不加 `--publish`。  
3. **密钥本机**：只读 `blog/.env`；禁止提交、禁止打印完整 Cookie。  
4. **只写做过的事**：对照 `docs/` 与代码，禁止编造。  
5. **失败不中断**：一平台失败继续下一个，最后汇总。  
6. **确认极简**：一行说明标题/平台/草稿，未反对再发。

## 脚本

```powershell
cd blog
python scripts/publish.py `
  --env .env `
  --title "标题" `
  --file "out\xxx-YYYYMMDD.md" `
  --platforms juejin,cnblogs `
  --tags "AI,RAG,Vue" `
  --brief "摘要不超过 100 字"
```

正式公开加 `--publish`。无 `.env` 时先按 `references/cookies.md` 配置。

## 平台

| 平台 | 方式 | 备注 |
|------|------|------|
| 掘金 | Cookie | 主目标 |
| 博客园 | MetaWeblog | 主目标 |
| 知乎/小红书/公众号 | 不自动发 | 可另给粘贴短版 |

## 模板

正文结构：`templates/stage-post.md`。
