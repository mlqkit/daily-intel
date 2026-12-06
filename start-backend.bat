@echo off
chcp 65001 >nul
cd /d "%~dp0backend"

if not exist ".venv\Scripts\python.exe" (
  echo [1/2] 首次运行，正在创建虚拟环境...
  python -m venv .venv
  if errorlevel 1 goto :fail
  .venv\Scripts\python.exe -m pip install -q --upgrade pip
  .venv\Scripts\python.exe -m pip install -q -r requirements.txt
  if errorlevel 1 goto :fail
)

if not exist ".env" (
  copy /y ".env.example" ".env" >nul
  echo 已生成 backend\.env，请按需修改数据库连接。
)

echo [2/2] 启动后端 http://127.0.0.1:8000
.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
goto :eof

:fail
echo.
echo 依赖安装失败，请检查网络或手动执行：
echo   cd backend
echo   python -m venv .venv
echo   .venv\Scripts\pip install -r requirements.txt
pause
