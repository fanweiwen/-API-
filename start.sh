#!/bin/bash

# 数据库API接口工具 - Linux启动脚本

echo "=========================================="
echo "  数据库API接口工具 - 启动脚本"
echo "=========================================="

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: Python3 未安装"
    exit 1
fi

# 检查pip是否安装
if ! command -v pip3 &> /dev/null; then
    echo "❌ 错误: pip3 未安装"
    exit 1
fi

echo "✅ 检查依赖..."

# 安装依赖（如果需要）
if [ ! -d "venv" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
echo "📦 安装/更新依赖..."
pip install -r requirements.txt

# 初始化数据库（首次运行）
if [ ! -f "app.db" ]; then
    echo "🗄️ 初始化数据库..."
    python -c "
from src.database.database import engine, SessionLocal
from src.database.models import Base, User
from passlib.context import CryptContext

# 创建所有表
Base.metadata.create_all(bind=engine)

# 创建管理员用户
db = SessionLocal()
existing_admin = db.query(User).filter(User.username == 'admin').first()
if not existing_admin:
    pwd_context = CryptContext(schemes=['pbkdf2_sha256'], deprecated='auto')
    admin_user = User(
        username='admin',
        email='admin@example.com',
        hashed_password=pwd_context.hash('admin'),
        is_active=True
    )
    db.add(admin_user)
    db.commit()
db.close()
"
    echo "✅ 数据库初始化完成"
fi

echo "🚀 启动服务..."
echo "服务地址: http://localhost:8000"
echo "登录凭据: admin / admin"
echo ""
echo "按 Ctrl+C 停止服务"
echo "=========================================="

# 启动Uvicorn服务
uvicorn src.app.main:app --host 0.0.0.0 --port 8000
