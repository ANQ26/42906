@echo off
echo ========================================
echo   校园异常行为智能分析系统
echo   Campus Abnormal Behavior Analysis
echo ========================================
echo.

echo [1/4] 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.9+
    pause
    exit /b 1
)
echo [完成] Python已安装

echo.
echo [2/4] 安装后端依赖...
cd backend
if not exist "venv" (
    echo 创建虚拟环境...
    python -m venv venv
)
call venv\Scripts\activate.bat
pip install -r requirements.txt -q
cd ..
echo [完成] 后端依赖已安装

echo.
echo [3/4] 安装前端依赖...
cd frontend
if not exist "node_modules" (
    echo 安装Node.js依赖...
    npm install
)
cd ..
echo [完成] 前端依赖已安装

echo.
echo [4/4] 启动服务...
echo.
echo ========================================
echo   服务启动中...
echo   后端服务: http://localhost:8000
echo   前端服务: http://localhost:5173
echo   API文档:  http://localhost:8000/docs
echo ========================================
echo.

start cmd /k "cd backend && call venv\Scripts\activate.bat && python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload"
timeout /t 3 /nobreak >nul
start cmd /k "cd frontend && npm run dev"

echo.
echo 服务已启动！请在浏览器中访问:
echo http://localhost:5173
echo.
pause
