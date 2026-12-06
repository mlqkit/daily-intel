@echo off
chcp 65001 >nul
cd /d "%~dp0frontend"

if not exist "node_modules" (
  echo [1/2] 首次运行，正在安装依赖...
  call npm install
  if errorlevel 1 goto :fail
)

echo [2/2] 启动前端 http://localhost:5173
call npm run dev
goto :eof

:fail
echo.
echo 依赖安装失败，请检查网络或手动执行 npm install
pause
