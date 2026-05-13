from fastapi import APIRouter
from .endpoints import auth, databases, api_generation

api_router = APIRouter()

# 注册路由
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(databases.router, prefix="/databases", tags=["databases"])
api_router.include_router(api_generation.router, prefix="/generate", tags=["api_generation"])
