#!/bin/bash
# DSL2Py API 服务启动脚本

echo "Starting DSL2Py API Server..."
echo "================================"
echo ""

# 检查环境变量
if [ -z "$DASHSCOPE_API_KEY" ]; then
    echo "Warning: DASHSCOPE_API_KEY not set"
    echo "Please set it with: export DASHSCOPE_API_KEY='your-api-key'"
    echo ""
fi

# 启动服务器
# 开发模式（自动重载）
# python3 app.py --reload

# 生产模式
python3 app.py --host 0.0.0.0 --port 8000 --log-level info

# 多进程模式（生产环境推荐）
# python3 app.py --host 0.0.0.0 --port 8000 --workers 4
