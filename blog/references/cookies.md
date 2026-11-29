# 如何配置发布凭证

文件：`blog/.env`（从 `blog/.env.example` 复制）。已被仓库根 `.gitignore` 忽略，**禁止**提交。

## 掘金 `JUEJIN_COOKIE`

**不要**看 `mcs.snssdk.com` / 统计埋点请求——那些通常没有掘金登录 Cookie。

1. 浏览器登录 https://juejin.cn（确认右上角已是你的头像）  
2. F12 → **Network** → 勾选 **Preserve log**  
3. 过滤框输入：`api.juejin.cn`（或只筛 `juejin`）  
4. 刷新页面，或点头像 / 进入「创作者中心」/「写文章」，让列表里出现业务请求  
5. 点一条域名是 **`api.juejin.cn`** 的请求（例如带 `user_api` / `content_api` / `passport`）  
6. 右侧 **Headers** → **Request Headers**  
7. 找到名为 **`cookie`** / **`Cookie`** 的那一行，复制**整段值**（很长，含 `sessionid` 等）  
8. 粘贴到 `blog/.env` 的 `JUEJIN_COOKIE=`

若 Headers 里仍没有 Cookie：

- 看 Network 表格是否有 **Cookie** 列（表头右键可勾选）  
- 或 Application → Cookies → `https://juejin.cn`，把重要项拼成 `k=v; k2=v2`（不如直接从 api 请求复制省事）

Cookie 过期后重新复制即可。发布脚本默认只建**草稿**。**不要把 Cookie 发到聊天里。**

## 博客园 MetaWeblog

1. 登录博客园 → 设置 → 博客设置  
2. 开启 **允许 MetaWeblog 博客客户端访问**  
3. `.env`：
   - `CNBLOGS_USERNAME=` 登录名（可为邮箱）  
   - `CNBLOGS_PASSWORD=` 登录密码或后台生成的**授权码**（推荐授权码）  
   - `CNBLOGS_BLOG_ID=` **必填推荐**：博客 URL 里的短名，如 `https://www.cnblogs.com/foo/` → `foo`（**不是** QQ 邮箱）  

`publish.py --draft` 时 `publish=false`（草稿）；`--publish` 才公开。

## 安全

- 只存在本机 `blog/.env`  

- Agent 回报时只显示掩码，不打印完整 Cookie  
- 云端 Agent / 分享对话前先确认未粘贴密钥  
