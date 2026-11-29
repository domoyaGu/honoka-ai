# Honoka — Agent 约定

## 目标

按现行 **`ROADMAP.md`（第 1 → 2 → 3 跳）** 推进本仓：主攻第 2 跳（大模型应用），第 1 跳保底叙事，第 3 跳作品加厚。目录见 `STRUCTURE.md`。

## 协作方式

| 角色 | 做什么 |
|------|--------|
| **用户** | 定当前在第几跳、验收标准；审风险 |
| **Agent** | 实现与补测、写 `docs/`；**按 ROADMAP 当前跳的优先项推进**，不散焦回旧「三主线百科」 |

要求：

1. **意图优先**：先对齐第几跳、本跳哪一项（如第 2 跳真流式），再改代码。  
2. **可回滚**：单次改动意图清晰；大改拆步。  
3. **教学残留**：关键路径中文注释 + 数据流说明。  
4. **知识落盘**：结论写入 `docs/`。  
5. **护栏**：高危先确认；工具白名单；用黄金问或手测验收。

## 硬约束

- 密钥只进 `.env`；禁止 `VITE_` 暴露模型 Key。  
- 演示只用 `data/samples/`；勿提交敏感原文。  
- 后端仅 `apps/api-java`（已无 Node API）。  

- 勿把 AI 对话 / RAG 拆成多个微前端子应用。  
- 微调须授权；无评测不上复杂自治 Agent。  
- 发文见 `blog/SKILL.md`；Cookie 只放 `blog/.env`。
- 写/改 `小说/**`：跟 `.cursor/rules/living-prose-novel.mdc` + `living-prose-novel` skill；**落盘前自检**，用户无需每次催。
- 写/改 `小说/九州英灵，随我收复河山/**`：叠 `九州英灵-设定词` + `.cursor/rules/九州英灵-正文.mdc`（禁废话不禁篇幅、章数不限、单线为主侧线按需、禁对标梗名）。
- 通读/查逻辑漏洞（剧情·设定·情感·开头结局）：跟 `novel-logic-audit` skill（全书→卷→章三遍，只查不改）；与改文笔 skill 分开。
- 本仓蓝烟缅因猫 **AI/3D 形象**（猫子柒田园风）：先读 `.cursor/skills/maine-coon-ai-cat-style/SKILL.md`；规则见 `.cursor/rules/maine-coon-ai-cat-style.mdc`。

## 注释约定

1. 文件头写清模块职责、对应第几跳。  
2. 流式 / Abort / 检索 / 工具调用等非显而易见逻辑写「为什么」。  
3. 导出 API / 类型写清用途。  
4. 不给平凡代码堆注释。  
5. Vue SFC：`<script setup>` 顶部说明页面职责。

## 合入

短分支 → PR → `main`；提交说明含中文。

## Git 网络

本仓 **Git 默认走代理**（`http://127.0.0.1:7897`），不通才直连。拉/推用 `scripts/git-proxy.ps1`；见 `docs/git-proxy.md`、`.cursor/rules/git-proxy.mdc`。

**即梦 CLI 相反：必须直连、不走代理。** 一律用 `scripts/jimeng-noproxy.ps1`；见 `docs/jimeng-noproxy.md`、`.cursor/rules/jimeng-noproxy.mdc`。
