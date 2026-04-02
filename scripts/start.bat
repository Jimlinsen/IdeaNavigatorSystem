@echo off
REM IdeaNavigator 启动脚本
REM Windows

echo 🧭 IdeaNavigator 启动中...
echo.

REM 获取脚本目录
set SCRIPT_DIR=%~dp0
set PROJECT_DIR=%SCRIPT_DIR%..

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python 未安装，请先安装 Python 3.8+
    exit /b 1
)

REM 检查 Node.js  
npm --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Node.js 未安装，请先安装 Node.js 18+
    exit /b 1
)

echo 📦 安装后端依赖...
cd /d "%PROJECT_DIR%\backend"
pip install -r requirements.txt -q

echo 📦 安装前端依赖...
cd /d "%PROJECT_DIR%\frontend"
call npm install --silent

echo.
echo ✅ 依赖安装完成！
echo.

echo 🚀 启动后端 API (端口 8000)...
cd /d "%PROJECT_DIR%\backend"
start "IdeaNavigator Backend" cmd /c "python -m uvicorn app.main:app --reload --port 8000"

timeout /t 2 /nobreak >nul

echo 🚀 启动前端 (端口 5173)...
cd /d "%PROJECT_DIR%\frontend"
start "IdeaNavigator Frontend" cmd /c "npm run dev"

echo.
echo ════════════════════════════════════════════
echo   🧭 IdeaNavigator 已启动!
echo ════════════════════════════════════════════
echo.
echo   前端界面: http://localhost:5173
echo   后端 API: http://localhost:8000
echo   API 文档: http://localhost:8000/docs
echo.
echo   关闭终端窗口以停止服务
echo.

pause
