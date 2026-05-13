# 数据库API接口工具

<br />

***

## 🎯 项目简介

**数据库API接口工具**是一款专为企业级应用设计的零代码REST API生成器，能够快速将数据库表转换为RESTful API接口。无需编写任何代码，只需简单配置即可为您的数据库生成完整的CRUD API。

### ✨ 项目亮点

| 🌟 亮点      | 描述                                   |
| ---------- | ------------------------------------ |
| **极速部署**   | 5分钟完成部署，即刻拥有完整的API服务                 |
| **多数据库兼容** | 原生支持Kingbase、PostgreSQL、MySQL、SQLite |
| **智能编码处理** | 自动处理GBK/UTF-8编码转换，完美兼容中文数据           |
| **企业级安全**  | JWT认证、密码加密、细粒度权限控制                   |
| **实时监控**   | 实时查看API调用统计、活跃用户、操作日志                |
| **跨平台运行**  | 完美支持Windows和Linux部署                  |
| **可视化管理**  | 直观的Web管理界面，操作简单上手                    |

### 🚀 为什么选择我们

1. **零代码生成** - 无需编写代码，一键生成完整API
2. **开箱即用** - 内置管理员账户，部署即可使用
3. **灵活扩展** - 支持多种数据库，轻松扩展业务
4. **安全可靠** - 企业级安全架构，数据安全有保障
5. **持续更新** - 持续迭代优化，紧跟技术趋势

***

## 📋 功能特性

| 功能              | 描述                               |
| --------------- | -------------------------------- |
| 🔌 **多数据库支持**   | Kingbase、PostgreSQL、MySQL、SQLite |
| 🚀 **零代码API生成** | 一键生成CRUD接口                       |
| 🔐 **JWT认证系统**  | 安全的用户登录和权限管理                     |
| 📊 **实时监控仪表盘**  | API调用统计、活跃用户、最近活动                |
| 🎨 **可视化管理界面**  | 数据库管理、API管理、用户管理                 |
| 🔄 **跨平台部署**    | Windows/Linux双平台支持               |
| 🔧 **数据库连接测试**  | 实时检测数据库连接状态                      |
| 📝 **活动日志记录**   | 完整的操作审计日志                        |

***

#

###

###

<br />

##

<br />

#

***

## 🚀 快速开始

### 系统要求

- **Python**: 3.8+
- **内存**: 至少 512MB
- **端口**: 8000（可自定义）

### 安装步骤

#### Windows平台

```powershell
# 1. 克隆项目
git clone <项目仓库地址>
cd <项目目录>

# 2. 创建虚拟环境
python -m venv venv

# 3. 激活虚拟环境
venv\Scripts\activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 启动服务
python -m uvicorn src.app.main:app --host 0.0.0.0 --port 8000

# 6. 停止服务（按 Ctrl+C 或在另一个终端执行）
# taskkill /F /IM python.exe
```

#### Linux平台

```bash
# 方法一：使用启动脚本（推荐）
git clone <项目仓库地址>
cd <项目目录>
chmod +x start.sh
./start.sh

# 方法二：手动启动
git clone <项目仓库地址>
cd <项目目录>
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn src.app.main:app --host 0.0.0.0 --port 8000

# 停止服务
# 方法一：按 Ctrl+C 停止
# 方法二：查找并杀死进程
# lsof -i :8000
# kill -9 <PID>
```

***

## 🔧 配置说明

### 环境变量

创建 `.env` 文件配置应用：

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

### 数据库连接字符串

| 数据库类型      | 连接字符串格式                                                           |
| ---------- | ----------------------------------------------------------------- |
| SQLite     | `sqlite:///./app.db`                                              |
| PostgreSQL | `postgresql://user:password@host:port/database`                   |
| MySQL      | `mysql+pymysql://user:password@host:port/database`                |
| Kingbase   | `kingbase://user:password@host:port/database?client_encoding=GBK` |

***

## 📖 使用指南

### 1. 登录系统

- **地址**: <http://localhost:8000/auth/login>
- **默认用户名**: admin
- **默认密码**: admin

### 2. 添加数据库

1. 点击左侧导航栏的"数据库管理"
2. 点击"添加数据库"按钮
3. 填写数据库名称、类型和连接字符串
4. 点击"保存"

### 3. 生成API

1. 点击左侧导航栏的"API生成"
2. 选择数据库和表
3. 点击"生成API"按钮
4. 生成的API端点会显示在下方列表中

### 4. 调用API

生成的API端点格式：

```
GET  http://localhost:8000/api/{数据库名}/{表名}
POST http://localhost:8000/api/{数据库名}/{表名}
GET  http://localhost:8000/api/{数据库名}/{表名}/{ID}
PUT  http://localhost:8000/api/{数据库名}/{表名}/{ID}
DELETE http://localhost:8000/api/{数据库名}/{表名}/{ID}
```

***

## 📊 仪表盘功能

- **数据库数量**: 显示已添加的数据库数量
- **API接口数**: 显示已生成的API端点数量
- **活跃用户**: 显示当前活跃用户数量
- **API调用次数**: 显示API总调用次数
- **最近活动**: 显示系统操作日志

***

## 🛠️ 技术栈

| 组件   | 技术                               | 版本     |
| ---- | -------------------------------- | ------ |
| 框架   | FastAPI                          | 0.100+ |
| 服务器  | Uvicorn                          | 0.23+  |
| ORM  | SQLAlchemy                       | 2.0+   |
| 数据库  | SQLite/PostgreSQL/MySQL/Kingbase | -      |
| 认证   | JWT                              | -      |
| 密码加密 | Passlib                          | 1.7+   |

***

## 📦 部署指南

### Windows部署

#### 开发环境

```powershell
# 安装依赖
pip install -r requirements.txt

# 启动开发服务器
python -m uvicorn src.app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### 生产环境

推荐使用IIS或NSSM作为Windows服务管理器。

### Linux部署

#### 使用systemd管理服务

创建 `/etc/systemd/system/dbapi.service` 文件：

```ini
[Unit]
Description=Database API Tool Service
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/path/to/project
ExecStart=/path/to/project/venv/bin/uvicorn src.app.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

启动服务：

```bash
sudo systemctl daemon-reload
sudo systemctl enable dbapi
sudo systemctl start dbapi
```

#### 使用Nginx反向代理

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
}
```

***

## 🔄 跨平台兼容性

| 功能    | Windows | Linux | 说明                  |
| ----- | ------- | ----- | ------------------- |
| 服务启动  | ✅       | ✅     | 使用uvicorn           |
| 数据库连接 | ✅       | ✅     | 支持多种数据库             |
| 文件路径  | ✅       | ✅     | 使用相对路径              |
| 进程管理  | ✅       | ✅     | Windows服务 / systemd |
| API功能 | ✅       | ✅     | 完全相同                |

***

## ❓ 常见问题

### Q1: 服务启动失败，端口被占用

**Windows**:

```powershell
netstat -ano | findstr :8000
taskkill /F /PID <PID>
```

**Linux**:

```bash
lsof -i :8000
kill -9 <PID>
```

### Q2: 数据库连接失败

1. 检查数据库服务是否运行
2. 检查连接字符串格式是否正确
3. 检查网络是否可达
4. 检查数据库用户名和密码

### Q3: API调用返回编码错误

对于Kingbase数据库，确保连接字符串包含 `client_encoding=GBK` 参数：

```
kingbase://user:password@host:port/database?client_encoding=GBK
```

### Q4: 登录失败

确保数据库已正确初始化：

```bash
python -c "
from src.database.database import engine, SessionLocal
from src.database.models import Base, User
from passlib.context import CryptContext

Base.metadata.create_all(bind=engine)
db = SessionLocal()
if not db.query(User).filter(User.username == 'admin').first():
    pwd_context = CryptContext(schemes=['pbkdf2_sha256'], deprecated='auto')
    db.add(User(username='admin', email='admin@example.com', hashed_password=pwd_context.hash('admin'), is_active=True))
    db.commit()
db.close()
"
```

***

## 📝 更新日志

### v0.1.0

- 初始版本
- 支持多数据库类型
- 一键API生成
- JWT用户认证
- 仪表盘监控
- 跨平台支持

***

## 📄 许可证

MIT License

***

## 📞 联系我们

如有问题或建议，请联系开发团队。
