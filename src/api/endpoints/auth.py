from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta
from config.config import settings
from src.database.database import get_db
from src.database.models import User
from pydantic import BaseModel

router = APIRouter()

# 密码加密上下文（使用PBKDF2避免密码长度限制）
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

# OAuth2密码Bearer
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")


class UserCreate(BaseModel):
    """用户创建模型"""
    username: str
    email: str
    password: str
    is_superuser: bool = False


class UserResponse(BaseModel):
    """用户响应模型"""
    id: int
    username: str
    email: str
    is_active: bool
    is_superuser: bool = False


class Token(BaseModel):
    """令牌模型"""
    access_token: str
    token_type: str


class TokenData(BaseModel):
    """令牌数据模型"""
    username: str | None = None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """获取密码哈希值"""
    # 截断密码长度（bcrypt限制72字节）
    truncated_password = password[:72]
    return pwd_context.hash(truncated_password)


def authenticate_user(db: Session, username: str, password: str) -> User | None:
    """认证用户"""
    user = db.query(User).filter(User.username == username).first()
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user

def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """创建访问令牌"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    """获取当前用户"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except JWTError:
        raise credentials_exception
    user = db.query(User).filter(User.username == token_data.username).first()
    if user is None:
        raise credentials_exception
    return user


async def get_current_active_user(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
    """获取当前活跃用户"""
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    
    # 更新用户最后活动时间
    current_user.last_activity = datetime.now()
    db.commit()
    
    return current_user


def add_activity_log(db: Session, activity_type: str, description: str, detail: str = None, username: str = None):
    """添加活动日志"""
    from src.database.models import ActivityLog
    log = ActivityLog(
        activity_type=activity_type,
        description=description,
        detail=detail,
        username=username
    )
    db.add(log)
    db.commit()


@router.post("/register", response_model=UserResponse)
async def register(user: UserCreate, db: Session = Depends(get_db)):
    """注册新用户"""
    # 检查用户名是否已存在
    db_user = db.query(User).filter(User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    # 检查邮箱是否已存在
    db_user = db.query(User).filter(User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # 截断密码长度（bcrypt限制72字节）
    truncated_password = user.password[:72]
    hashed_password = get_password_hash(truncated_password)
    
    # 创建新用户
    db_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
        is_superuser=user.is_superuser
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    # 记录活动日志
    add_activity_log(db, "user_register", "新用户注册", user.email)
    
    return db_user


@router.post("/token", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """用户登录获取令牌"""
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 更新用户最后活动时间
    user.last_activity = datetime.now()
    db.commit()
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_active_user)):
    """获取当前用户信息"""
    return current_user


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_active_user)):
    """退出登录"""
    # JWT是无状态的，不需要在服务器端处理退出登录
    # 前端需要清除本地存储的token
    return {"message": "Logout successful"}


@router.get("/users", response_model=list[UserResponse])
async def get_users(db: Session = Depends(get_db)):
    """获取用户列表"""
    # 暂时移除认证要求，方便前端获取用户列表
    users = db.query(User).all()
    print(f"Retrieved {len(users)} users from database")
    for user in users:
        print(f"User: {user.username}, is_active: {user.is_active}")
    return users


@router.get("/active-users/count")
async def get_active_users_count(db: Session = Depends(get_db)):
    """获取活跃用户数量（最近24小时内有活动的用户）"""
    from datetime import datetime, timedelta
    twenty_four_hours_ago = datetime.now() - timedelta(hours=24)
    
    # 统计最近24小时内有活动的用户
    active_users_count = db.query(User).filter(
        User.last_activity >= twenty_four_hours_ago
    ).count()
    
    print(f"Active users in last 24 hours: {active_users_count}")
    return {"count": active_users_count}


@router.get("/activity-logs")
async def get_activity_logs(db: Session = Depends(get_db), limit: int = 10):
    """获取最近的活动日志"""
    from src.database.models import ActivityLog
    logs = db.query(ActivityLog)\
        .order_by(ActivityLog.created_at.desc())\
        .limit(limit)\
        .all()
    
    result = []
    for log in logs:
        result.append({
            "id": log.id,
            "activity_type": log.activity_type,
            "description": log.description,
            "detail": log.detail,
            "username": log.username,
            "created_at": log.created_at.isoformat()
        })
    
    return result


class UpdateUserRequest(BaseModel):
    """更新用户请求模型"""
    username: str
    email: str


@router.put("/users/{user_id}")
async def update_user(user_id: int, request: UpdateUserRequest, db: Session = Depends(get_db)):
    """更新用户信息"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.username = request.username
    user.email = request.email
    db.commit()
    db.refresh(user)
    
    return user


class ChangePasswordRequest(BaseModel):
    """修改密码请求模型"""
    old_password: str
    new_password: str


@router.put("/users/{user_id}/change-password")
async def change_password(user_id: int, request: ChangePasswordRequest, db: Session = Depends(get_db)):
    """修改用户密码"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # 验证旧密码
    if not verify_password(request.old_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Old password is incorrect")
    
    # 更新新密码
    user.hashed_password = get_password_hash(request.new_password)
    db.commit()
    
    return {"message": "Password changed successfully"}


@router.delete("/users/{user_id}")
async def delete_user(user_id: int, db: Session = Depends(get_db)):
    """删除用户"""
    # 暂时移除认证要求，方便前端测试
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    db.delete(user)
    db.commit()
    
    return {"message": "User deleted successfully"}


class ForgotPasswordRequest(BaseModel):
    """忘记密码请求模型"""
    username: str
    email: str


@router.post("/forgot-password")
async def forgot_password(request: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """忘记密码，验证用户信息"""
    # 查找用户
    user = db.query(User).filter(User.username == request.username, User.email == request.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": "User verified successfully"}


class ResetPasswordRequest(BaseModel):
    """重置密码请求模型"""
    username: str
    password: str


@router.post("/reset-password")
async def reset_password(request: ResetPasswordRequest, db: Session = Depends(get_db)):
    """重置密码"""
    # 查找用户
    user = db.query(User).filter(User.username == request.username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # 更新密码
    hashed_password = get_password_hash(request.password)
    user.hashed_password = hashed_password
    db.commit()
    
    return {"message": "Password reset successfully"}
