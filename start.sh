#!/bin/bash

echo "========================================"
echo "   在线考试系统 - 快速启动"
echo "========================================"
echo ""

# 检查虚拟环境是否存在
if [ ! -d ".venv" ]; then
    echo "[错误] 虚拟环境不存在，正在创建..."
    python3 -m venv .venv
    echo "[完成] 虚拟环境创建成功"
    echo ""
fi

# 激活虚拟环境
echo "[1/3] 激活虚拟环境..."
source .venv/bin/activate

# 检查依赖是否安装
echo "[2/3] 检查依赖包..."
python -c "import flask" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "[提示] 依赖包未安装，正在安装..."
    pip install -r requirements.txt
    echo "[完成] 依赖包安装成功"
else
    echo "[完成] 依赖包已安装"
fi

# 启动应用并打开浏览器
echo "[3/3] 启动应用..."
echo ""
echo "========================================"
echo "   应用正在启动..."
echo "   访问地址: http://127.0.0.1:5000/"
echo "   管理员账号: admin@example.com"
echo "   管理员密码: admin123"
echo "========================================"
echo ""

# 等待2秒后打开浏览器
sleep 2

# 检测操作系统并打开浏览器
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    open http://127.0.0.1:5000/
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    # Linux
    xdg-open http://127.0.0.1:5000/ 2>/dev/null || firefox http://127.0.0.1:5000/ 2>/dev/null || google-chrome http://127.0.0.1:5000/ 2>/dev/null
fi

# 启动Flask应用
python run.py
