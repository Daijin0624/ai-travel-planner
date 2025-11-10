#!/bin/bash
echo "========================================"
echo " 升级 OpenAI 库以解决 proxies 错误"
echo "========================================"
echo ""

echo "正在升级 openai 库到最新版本..."
pip install --upgrade openai

echo ""
echo "========================================"
echo " 升级完成！"
echo "========================================"
echo ""
echo "现在可以重新启动应用了"
echo "运行: ./run.sh"
echo ""

