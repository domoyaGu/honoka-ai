# 即梦 CLI 不走代理

本仓 **Git 默认走代理**；**即梦 `jimeng-novel` 必须直连**，不要走 `127.0.0.1:7897`（易超时/异常）。

| 项 | 值 |
|----|----|
| 入口 | `scripts/jimeng-noproxy.ps1` |
| 行为 | 启动前清除 `HTTP(S)_PROXY` / `ALL_PROXY` 等，再调用 `jimeng-novel` |
| exe | 默认搜 `%USERPROFILE%\.local\share\jimeng-novel\releases\`；可用 `HONOKA_JIMENG` 指定 |

```powershell
powershell -NoProfile -File .\scripts\jimeng-noproxy.ps1 status -j
powershell -NoProfile -File .\scripts\jimeng-noproxy.ps1 generate-image ...
powershell -NoProfile -File .\scripts\jimeng-noproxy.ps1 generate-video ...
```

Agent：凡跑即梦 CLI，一律经本脚本；禁止裸跑并继承系统代理。
