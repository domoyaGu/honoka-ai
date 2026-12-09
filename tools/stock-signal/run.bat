@echo off
chcp 65001 >nul
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
  echo [错误] 未找到 python，请先安装 Python 3.10+ 并勾选 Add to PATH
  pause
  exit /b 1
)

echo [1/3] 检查依赖（仅缺包时才安装，可能稍慢）...
python -c "import flask,requests,matplotlib" 2>nul
if errorlevel 1 (
  echo [依赖缺失] 正在安装 requirements.txt ...
  python -m pip install -r requirements.txt
  if errorlevel 1 (
    echo [错误] 依赖安装失败，页面不会起来
    pause
    exit /b 1
  )
) else (
  echo [依赖] flask / requests / matplotlib 已就绪
)

echo [2/3] 启动服务...
echo 浏览器请打开: http://127.0.0.1:8765
echo 若打不开: 看本窗口有没有报错；装依赖时 8765 还不会监听
echo 关闭本窗口即停止服务
echo.

python app.py
set ERR=%ERRORLEVEL%
echo.
if not "%ERR%"=="0" (
  echo [错误] app.py 退出码 %ERR% —— 服务已停，localhost:8765 会没反应
) else (
  echo [提示] 服务已正常退出
)
pause
