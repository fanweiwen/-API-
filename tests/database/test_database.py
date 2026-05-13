import sys
import os
from sqlalchemy.orm import sessionmaker

# 添加项目根目录到Python导入路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.database import engine, Base
from src.database.models import User, Database
import pytest


@pytest.fixture
def db_session():
    """创建数据库会话"""
    # 创建表
    Base.metadata.create_all(bind=engine)
    # 创建会话
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    # 清理
    session.close()
    Base.metadata.drop_all(bind=engine)


def test_create_user(db_session):
    """测试创建用户"""
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password="hashedpassword",
        is_active=True,
        is_superuser=False
    )
    db_session.add(user)
    db_session.commit()
    
    # 验证用户是否创建成功
    db_user = db_session.query(User).filter(User.username == "testuser").first()
    assert db_user is not None
    assert db_user.username == "testuser"
    assert db_user.email == "test@example.com"


def test_create_database(db_session):
    """测试创建数据库配置"""
    database = Database(
        name="test_db",
        connection_string="sqlite:///./test.db",
        db_type="sqlite",
        is_active=True
    )
    db_session.add(database)
    db_session.commit()
    
    # 验证数据库配置是否创建成功
    db_database = db_session.query(Database).filter(Database.name == "test_db").first()
    assert db_database is not None
    assert db_database.connection_string == "sqlite:///./test.db"
    assert db_database.db_type == "sqlite"
    assert db_database.is_active is True
