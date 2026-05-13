# 数据库API接口工具 - Linux部署指南

## 一、系统要求

- **操作系统**: Linux (Ubuntu 18.04+, CentOS 7+, Debian 10+)
- **Python**: 3.8+
- **内存**: 至少 512MB
- **端口**: 需要开放 8000 端口（可自定义）

## 二、安装步骤

### 1. 安装依赖

```bash
# 更新系统
sudo apt update && sudo apt upgrade -y

# 安装Python和相关依赖
sudo apt install -y python3 python3-pip python3-venv git
```

### 2. 克隆项目

```bash
# 克隆项目到服务器
git clone <项目仓库地址>
cd <项目目录>
```

### 3. 使用启动脚本（推荐）

```bash
# 赋予脚本执行权限
chmod +x start.sh

# 启动服务
./start.sh
```

### 4. 手动安装（可选）

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动服务
uvicorn src.app.main:app --host 0.0.0.0 --port 8000
```

## 三、配置说明

### 环境变量

项目使用 `.env` 文件进行配置：

```env
# 数据库配置
DATABASE_URL=sqlite:///./app.db

# JWT配置
SECRET_KEY=your-secret-key-here-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# 应用配置
APP_NAME=DBApi
APP_VERSION=0.1.0
DEBUG=True
```

### 生产环境注意事项

1. **修改SECRET_KEY**：生成一个安全的密钥
   ```bash
   python3 -c "import secrets; print(secrets.token_hex(32))"
   ```

2. **设置DEBUG=False**：生产环境禁用调试模式

3. **使用更安全的数据库**：建议使用PostgreSQL或MySQL

4. **配置反向代理**：使用Nginx作为反向代理

## 四、Nginx配置示例

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # WebSocket支持（如果需要）
    location /ws {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

## 五、使用systemd管理服务

创建 `/etc/systemd/system/dbapi.service` 文件：

```ini
[Unit]
Description=Database API Tool Service
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/path/to/your/project
ExecStart=/path/to/your/project/venv/bin/uvicorn src.app.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

启用并启动服务：

```bash
sudo systemctl daemon-reload
sudo systemctl enable dbapi
sudo systemctl start dbapi

# 查看状态
sudo systemctl status dbapi

# 查看日志
journalctl -u dbapi -f
```

## 六、访问服务

- **登录地址**: http://your-server-ip:8000/auth/login
- **管理后台**: http://your-server-ip:8000/admin
- **默认凭据**: admin / admin

## 七、跨平台兼容性说明

本项目已设计为跨平台运行：

| 功能 | Windows | Linux | 说明 |
|------|---------|-------|------|
| 服务启动 | ✅ | ✅ | 使用uvicorn |
| 数据库连接 | ✅ | ✅ | SQLite/PostgreSQL/MySQL |
| 文件路径 | ✅ | ✅ | 使用相对路径 |
| 进程管理 | ✅ | ✅ | 支持systemd |

## 八、常见问题

### 1. 端口被占用

```bash
# 查找占用端口的进程
lsof -i :8000

# 杀死进程
kill -9 <PID>
```

### 2. 权限问题

```bash
# 确保项目目录有正确的权限
chown -R www-data:www-data /path/to/project
```

### 3. 依赖安装失败

```bash
# 更新pip
pip install --upgrade pip

# 安装编译依赖（某些包需要）
sudo apt install -y build-essential python3-dev
```

## 九、技术栈

- **框架**: FastAPI
- **数据库**: SQLite (默认) / PostgreSQL / MySQL / Kingbase
- **认证**: JWT
- **服务器**: Uvicorn
- **ORM**: SQLAlchemy
