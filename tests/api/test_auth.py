import sys
import os
from fastapi.testclient import TestClient

# 添加项目根目录到Python导入路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app.main import app
from src.database.database import engine, Base
import pytest


@pytest.fixture
def client():
    """创建测试客户端"""
    # 创建表
    Base.metadata.create_all(bind=engine)
    yield TestClient(app)
    # 清理
    Base.metadata.drop_all(bind=engine)


def test_register(client):
    """测试用户注册"""
    response = client.post(
        "/api/auth/register",
        json={
            "username": "testuser",
            "email": "test@example.com",
            "password": "password123"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "testuser"
    assert data["email"] == "test@example.com"
    assert "id" in data


def test_login(client):
    """测试用户登录"""
    # 先注册用户
    client.post(
        "/api/auth/register",
        json={
            "username": "testuser",
            "email": "test@example.com",
            "password": "password123"
        }
    )
    
    # 登录
    response = client.post(
        "/api/auth/token",
        data={
            "username": "testuser",
            "password": "password123"
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_get_me(client):
    """测试获取当前用户信息"""
    # 先注册用户
    client.post(
        "/api/auth/register",
        json={
            "username": "testuser",
            "email": "test@example.com",
            "password": "password123"
        }
    )
    
    # 登录获取令牌
    login_response = client.post(
        "/api/auth/token",
        data={
            "username": "testuser",
            "password": "password123"
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    token = login_response.json()["access_token"]
    
    # 获取用户信息
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "testuser"
    assert data["email"] == "test@example.com"
