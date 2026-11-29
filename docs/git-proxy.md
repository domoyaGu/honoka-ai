# 本仓 Git 代理约定

默认走本地代理；**代理不通才直连**。

| 项 | 值 |
|----|----|
| 默认代理 | `http://127.0.0.1:7897`（可用环境变量 `HONOKA_GIT_PROXY` 覆盖） |
| 入口脚本 | `scripts/git-proxy.ps1` |
| 行为 | 先探测代理端口 → 通：HTTPS + proxy 拉/推；不通或代理路径失败 → 清 proxy 直连重试 |

## Agent / 本机用法

```powershell
powershell -NoProfile -File .\scripts\git-proxy.ps1 pull
powershell -NoProfile -File .\scripts\git-proxy.ps1 fetch origin
powershell -NoProfile -File .\scripts\git-proxy.ps1 status -sb
powershell -NoProfile -File .\scripts\git-proxy.ps1 push -u origin HEAD
```

不要对 `origin`（SSH）裸跑长时间无超时的 `git pull`：墙内 SSH 常挂死；脚本会把 `git@github.com:` 临时改写成 `https://github.com/`。

## 一次性写入本仓 local 配置（可选）

在仓库根目录执行（只改 `.git/config`，不进版本库）：

```powershell
git config --local http.proxy http://127.0.0.1:7897
git config --local https.proxy http://127.0.0.1:7897
git config --local url."https://github.com/".insteadOf "git@github.com:"
git config --local url."https://github.com/".insteadOf "ssh://git@github.com/"
```

关掉代理强制直连时：

```powershell
git config --local --unset http.proxy
git config --local --unset https.proxy
```

仍推荐日常用 `scripts/git-proxy.ps1`，以便「不通才直连」。
