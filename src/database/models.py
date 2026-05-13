from sqlalchemy import Column, Integer, String, Boolean, DateTime, BigInteger
from .database import Base
from datetime import datetime


class User(Base):
    """用户模型"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    last_activity = Column(DateTime)


class Database(Base):
    """数据库连接配置模型"""
    __tablename__ = "databases"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    connection_string = Column(String)
    db_type = Column(String)  # postgres, mysql, sqlite, kingbase
    is_active = Column(Boolean, default=True)


class GeneratedAPI(Base):
    """生成的API端点模型"""
    __tablename__ = "generated_apis"
    
    id = Column(Integer, primary_key=True, index=True)
    api_group_id = Column(String, index=True)
    database_name = Column(String, index=True)
    table_name = Column(String, index=True)
    endpoint = Column(String)
    endpoint_url = Column(String)
    method = Column(String)
    created_at = Column(DateTime, default=datetime.now)


class APICallStats(Base):
    """API调用统计模型"""
    __tablename__ = "api_call_stats"
    
    id = Column(Integer, primary_key=True, index=True)
    total_calls = Column(BigInteger, default=0)
    last_updated = Column(DateTime, default=datetime.now)


class ActivityLog(Base):
    """活动日志模型"""
    __tablename__ = "activity_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    activity_type = Column(String, index=True)  # database_add, api_generate, user_register, api_call
    description = Column(String)
    detail = Column(String)
    username = Column(String)
    created_at = Column(DateTime, default=datetime.now)
