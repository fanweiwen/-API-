import sys
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# 添加项目根目录到Python导入路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from config.config import settings
from src.api import api_router
from src.database.database import engine, Base
from src.api.endpoints.auth import get_current_active_user
from src.database.models import User
from fastapi import Depends
from sqlalchemy.orm import Session
from src.database.database import get_db

# 创建数据库表
Base.metadata.create_all(bind=engine)

# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="零代码REST API生成器"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中应该设置具体的域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件
static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# 注册路由
app.include_router(api_router, prefix="/api")

# 导入动态API处理函数
from src.api.endpoints.api_generation import dynamic_api_handler
from src.database.database import get_db

# 添加动态API路由
app.add_route("/api/{database}/{table}", dynamic_api_handler, methods=["GET", "POST", "PUT", "DELETE"])
app.add_route("/api/{database}/{table}/{id}", dynamic_api_handler, methods=["GET", "PUT", "DELETE"])

# 全局异常处理
from fastapi import Request
from fastapi.responses import JSONResponse

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理"""
    import traceback
    error_traceback = traceback.format_exc()
    print(f"Global exception: {exc}")
    print(error_traceback)
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {str(exc)}"}
    )


@app.get("/")
async def root():
    """根路径"""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/auth/login")


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


@app.get("/admin")
async def admin():
    """管理后台"""
    from fastapi.responses import FileResponse
    admin_html = os.path.join(static_dir, "index.html")
    return FileResponse(admin_html)


@app.get("/auth/login")
async def login():
    """登录页面"""
    from fastapi.responses import FileResponse
    login_html = os.path.join(static_dir, "login.html")
    return FileResponse(login_html)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )
