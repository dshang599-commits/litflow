@echo off
chcp 65001 >nul
title LitFlow 一键安装程序
color 0B

echo.
echo ╔══════════════════════════════════════════╗
echo ║           ⚡ LitFlow 安装程序             ║
echo ║      AI 驱动的学术写作助手 v1.3           ║
echo ╚══════════════════════════════════════════╝
echo.

:: ==========================================
:: 第1步：检查 Python
:: ==========================================
echo [1/5] 检查 Python 环境...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [✗] 未检测到 Python，正在尝试安装...
    echo.
    echo 正在下载 Python 3.12...
    powershell -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.4/python-3.12.4-amd64.exe' -OutFile '%TEMP%\python-installer.exe'"
    echo 正在安装 Python（请在弹出的安装窗口中确认）...
    start /wait %TEMP%\python-installer.exe /quiet InstallAllUsers=1 PrependPath=1
    del %TEMP%\python-installer.exe
    echo.
    echo 请重新运行此安装脚本。
    pause
    exit /b
)

for /f "tokens=2" %%v in ('python --version 2^>^&1') do echo [✓] Python %%v 已就绪

:: ==========================================
:: 第2步：升级 pip
:: ==========================================
echo.
echo [2/5] 升级 pip...
python -m pip install --upgrade pip --quiet
echo [✓] pip 已是最新

:: ==========================================
:: 第3步：安装依赖
:: ==========================================
echo.
echo [3/5] 安装项目依赖（可能需要几分钟）...
cd /d "%~dp0"
pip install -r requirements.txt --quiet
if %errorlevel% neq 0 (
    echo [✗] 依赖安装失败，请检查网络连接后重试
    pause
    exit /b
)
echo [✓] 所有依赖安装完成

:: ==========================================
:: 第4步：配置 Streamlit
:: ==========================================
echo.
echo [4/5] 配置 Streamlit...
if not exist "%USERPROFILE%\.streamlit" mkdir "%USERPROFILE%\.streamlit"

:: 写入全局配置（跳过邮箱提示 + 自动打开浏览器）
(
echo [browser]
echo gatherUsageStats = false
echo.
echo [server]
echo headless = false
) > "%USERPROFILE%\.streamlit\config.toml"

:: 写入 credentials（跳过邮箱输入）
(
echo [general]
echo email = ""
) > "%USERPROFILE%\.streamlit\credentials.toml"

echo [✓] Streamlit 配置完成

:: ==========================================
:: 第5步：创建桌面快捷方式
:: ==========================================
echo.
echo [5/5] 创建快捷方式...

:: 创建启动脚本
set START_BAT=%~dp0启动LitFlow.bat
(
echo @echo off
echo chcp 65001 ^>nul
echo cd /d "%~dp0"
echo echo 正在启动 LitFlow...
echo echo.
echo streamlit run app.py
echo pause
) > "%START_BAT%"

:: 创建桌面快捷方式
powershell -Command "$ws = New-Object -ComObject WScript.Shell; $sc = $ws.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\LitFlow.lnk'); $sc.TargetPath = '%START_BAT%'; $sc.WorkingDirectory = '%~dp0'; $sc.Description = 'LitFlow - AI 驱动的学术写作助手'; $sc.Save()" 2>nul

if exist "%USERPROFILE%\Desktop\LitFlow.lnk" (
    echo [✓] 桌面快捷方式已创建
) else (
    echo [!] 快捷方式创建失败（不影响使用，可手动运行 启动LitFlow.bat）
)

:: ==========================================
:: 完成
:: ==========================================
echo.
echo ╔══════════════════════════════════════════╗
echo ║          ✨ 安装完成！                    ║
echo ║                                          ║
echo ║  桌面已生成 LitFlow 快捷方式，双击即可启动  ║
echo ║                                          ║
echo ║  📌 启动后请先在左侧边栏配置：             ║
echo ║     1. 文本 AI → 输入 API Key              ║
echo ║     2. 图片 AI → 输入 API Key（可选）       ║
echo ║                                          ║
echo ║  📌 API Key 获取地址：                     ║
echo ║     DeepSeek: platform.deepseek.com       ║
echo ║     图片生成: aimlapi.com                  ║
echo ║                                          ║
echo ║  📌 勾选「记住API Key」下次无需重新输入     ║
echo ╚══════════════════════════════════════════╝
echo.
start "" "%START_BAT%"
echo 正在启动 LitFlow...
timeout /t 5 >nul
pause
