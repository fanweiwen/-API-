from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from src.database.database import get_db
from src.database.models import Database as DatabaseModel
from pydantic import BaseModel
from src.api.endpoints.auth import get_current_active_user, User
import sqlalchemy

def test_database_connection(connection_string: str) -> bool:
    """测试数据库连接"""
    try:
        # 创建引擎并测试连接
        engine = sqlalchemy.create_engine(connection_string)
        with engine.connect() as conn:
            # 执行一个简单的查询测试连接
            conn.execute(sqlalchemy.text("SELECT 1"))
        return True
    except Exception as e:
        print(f"Database connection test failed: {str(e)}")
        return False

router = APIRouter()


class DatabaseCreate(BaseModel):
    """数据库创建模型"""
    name: str
    connection_string: str
    db_type: str  # postgres, mysql, sqlite


class DatabaseUpdate(BaseModel):
    """数据库更新模型"""
    name: str | None = None
    connection_string: str | None = None
    db_type: str | None = None
    is_active: bool | None = None


class DatabaseResponse(BaseModel):
    """数据库响应模型"""
    id: int
    name: str
    connection_string: str
    db_type: str
    is_active: bool
    status: str  # online/offline based on actual connection


@router.post("/", response_model=DatabaseResponse)
async def create_database(
    database: DatabaseCreate,
    db: Session = Depends(get_db)
):
    """创建数据库连接配置"""
    # 检查名称是否已存在
    db_database = db.query(DatabaseModel).filter(DatabaseModel.name == database.name).first()
    if db_database:
        raise HTTPException(status_code=400, detail="Database name already exists")
    # 创建新数据库配置
    db_database = DatabaseModel(
        name=database.name,
        connection_string=database.connection_string,
        db_type=database.db_type,
        is_active=True
    )
    db.add(db_database)
    db.commit()
    db.refresh(db_database)
    
    # 记录活动日志
    from src.api.endpoints.auth import add_activity_log
    add_activity_log(db, "database_add", "添加了新数据库", database.name)
    
    # 添加状态字段
    is_connected = test_database_connection(db_database.connection_string)
    response = db_database.__dict__.copy()
    response['status'] = 'online' if is_connected else 'offline'
    return response


@router.get("/", response_model=List[DatabaseResponse])
async def get_databases(
    db: Session = Depends(get_db)
):
    """获取所有数据库连接配置"""
    databases = db.query(DatabaseModel).all()
    result = []
    for db_database in databases:
        is_connected = test_database_connection(db_database.connection_string)
        result.append({
            'id': db_database.id,
            'name': db_database.name,
            'connection_string': db_database.connection_string,
            'db_type': db_database.db_type,
            'is_active': db_database.is_active,
            'status': 'online' if is_connected else 'offline'
        })
    return result


@router.get("/{database_id}", response_model=DatabaseResponse)
async def get_database(
    database_id: int,
    db: Session = Depends(get_db)
):
    """获取指定数据库连接配置"""
    database = db.query(DatabaseModel).filter(DatabaseModel.id == database_id).first()
    if not database:
        raise HTTPException(status_code=404, detail="Database not found")
    # 添加状态字段
    is_connected = test_database_connection(database.connection_string)
    return {
        'id': database.id,
        'name': database.name,
        'connection_string': database.connection_string,
        'db_type': database.db_type,
        'is_active': database.is_active,
        'status': 'online' if is_connected else 'offline'
    }


@router.put("/{database_id}", response_model=DatabaseResponse)
async def update_database(
    database_id: int,
    database: DatabaseUpdate,
    db: Session = Depends(get_db)
):
    """更新数据库连接配置"""
    db_database = db.query(DatabaseModel).filter(DatabaseModel.id == database_id).first()
    if not db_database:
        raise HTTPException(status_code=404, detail="Database not found")
    # 更新字段
    update_data = database.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_database, field, value)
    db.commit()
    db.refresh(db_database)
    # 添加状态字段
    is_connected = test_database_connection(db_database.connection_string)
    return {
        'id': db_database.id,
        'name': db_database.name,
        'connection_string': db_database.connection_string,
        'db_type': db_database.db_type,
        'is_active': db_database.is_active,
        'status': 'online' if is_connected else 'offline'
    }


@router.delete("/{database_id}")
async def delete_database(
    database_id: int,
    db: Session = Depends(get_db)
):
    """删除数据库连接配置"""
    db_database = db.query(DatabaseModel).filter(DatabaseModel.id == database_id).first()
    if not db_database:
        raise HTTPException(status_code=404, detail="Database not found")
    db.delete(db_database)
    db.commit()
    return {"message": "Database deleted successfully"}


@router.get("/{database_id}/status")
async def get_database_status(
    database_id: int,
    db: Session = Depends(get_db)
):
    """异步获取数据库连接状态"""
    db_database = db.query(DatabaseModel).filter(DatabaseModel.id == database_id).first()
    if not db_database:
        raise HTTPException(status_code=404, detail="Database not found")
    
    is_connected = test_database_connection(db_database.connection_string)
    return {
        'database_id': database_id,
        'status': 'online' if is_connected else 'offline'
    }
