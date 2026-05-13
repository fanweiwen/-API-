import sys
import os
from fastapi.testclient import TestClient

# 添加项目根目录到Python导入路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app.main import app
from src.database.database import engine, Base
from src.database.models import Database, User
from sqlalchemy.orm import sessionmaker
import pytest


@pytest.fixture
def client():
    """创建测试客户端"""
    # 创建表
    Base.metadata.create_all(bind=engine)
    yield TestClient(app)
    # 清理
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    """创建数据库会话"""
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def auth_token(client, db_session):
    """创建用户并获取认证令牌"""
    # 创建用户
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password="$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW"  # password123
    )
    db_session.add(user)
    db_session.commit()
    
    # 登录获取令牌
    response = client.post(
        "/api/auth/token",
        data={
            "username": "testuser",
            "password": "password123"
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    return response.json()["access_token"]


def test_create_database(client, auth_token):
    """测试创建数据库配置"""
    response = client.post(
        "/api/databases/",
        json={
            "name": "test_db",
            "connection_string": "sqlite:///./test.db",
            "db_type": "sqlite"
        },
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "test_db"
    assert data["connection_string"] == "sqlite:///./test.db"
    assert data["db_type"] == "sqlite"


def test_get_databases(client, auth_token, db_session):
    """测试获取数据库列表"""
    # 创建数据库配置
    database = Database(
        name="test_db",
        connection_string="sqlite:///./test.db",
        db_type="sqlite",
        is_active=True
    )
    db_session.add(database)
    db_session.commit()
    
    response = client.get(
        "/api/databases/",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "test_db"
