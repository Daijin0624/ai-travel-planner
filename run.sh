#!/bin/bash

echo "Starting AI Travel Planner..."
echo ""

# 检查虚拟环境是否存在
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
echo "Installing dependencies..."
pip install -r requirements.txt

# 检查配置文件
if [ ! -f "config.ini" ]; then
    echo ""
    echo "WARNING: config.ini not found!"
    echo "Please copy config.example.ini to config.ini and configure your API keys."
    echo "Or you can configure API keys in the Settings page after starting the app."
    echo ""
    read -p "Press Enter to continue..."
fi

# 启动应用
echo ""
echo "Starting application..."
echo "Access the app at: http://localhost:5000"
echo "Press Ctrl+C to stop the server"
echo ""
python app.py

