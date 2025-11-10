@echo off
echo Starting AI Travel Planner...
echo.

REM 检查虚拟环境是否存在
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM 激活虚拟环境
call venv\Scripts\activate.bat

REM 安装依赖
echo Installing dependencies...
pip install -r requirements.txt

REM 检查配置文件
if not exist "config.ini" (
    echo.
    echo WARNING: config.ini not found!
    echo Please copy config.example.ini to config.ini and configure your API keys.
    echo Or you can configure API keys in the Settings page after starting the app.
    echo.
    pause
)

REM 启动应用
echo.
echo Starting application...
echo Access the app at: http://localhost:5000
echo Press Ctrl+C to stop the server
echo.
python app.py

