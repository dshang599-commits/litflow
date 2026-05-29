@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在启动 LitFlow...
echo 浏览器将自动打开 http://localhost:8501
echo 关闭此窗口即可停止服务
echo.
streamlit run app.py
pause
