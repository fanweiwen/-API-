from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker
from typing import Dict, List, Any
import json
import pymysql
import re

# 配置 pymysql 作为 MySQL 驱动
pymysql.install_as_MySQLdb()

# Custom dialect for Kingbase to handle version detection
from sqlalchemy.dialects.postgresql.psycopg2 import PGDialect_psycopg2
from sqlalchemy.dialects import registry

class KingbaseDialect(PGDialect_psycopg2):
    def _get_server_version_info(self, connection):
        # Return a compatible version string
        return (8, 6, 8)

# Register the custom dialect with SQLAlchemy
registry.register('kingbase', 'src.api.endpoints.api_generation', 'KingbaseDialect')

from src.database.models import Database as DatabaseModel, GeneratedAPI, APICallStats
from src.database.database import get_db, engine, Base, SessionLocal
from sqlalchemy.orm import Session
from src.api.endpoints.auth import get_current_active_user, User
from pydantic import BaseModel
from datetime import datetime

# 用于存储生成的API端点（内存缓存）
generated_apis = {}

# 用于统计API调用次数（内存缓存）
api_call_count = 0

# 初始化时从数据库加载API调用次数
def load_api_call_count():
    """从数据库加载API调用次数"""
    global api_call_count
    db = SessionLocal()
    try:
        stats = db.query(APICallStats).first()
        if stats:
            api_call_count = stats.total_calls
            print(f"Loaded API call count from database: {api_call_count}")
        else:
            # 如果没有记录，创建一个新记录
            stats = APICallStats(total_calls=0)
            db.add(stats)
            db.commit()
            print("Created new API call stats record")
    except Exception as e:
        print(f"Error loading API call count: {str(e)}")
    finally:
        db.close()

# 保存API调用次数到数据库
def save_api_call_count():
    """保存API调用次数到数据库"""
    global api_call_count
    db = SessionLocal()
    try:
        stats = db.query(APICallStats).first()
        if stats:
            stats.total_calls = api_call_count
            stats.last_updated = datetime.now()
        else:
            stats = APICallStats(total_calls=api_call_count)
            db.add(stats)
        db.commit()
        print(f"Saved API call count to database: {api_call_count}")
    except Exception as e:
        print(f"Error saving API call count: {str(e)}")
    finally:
        db.close()

# 初始化加载
load_api_call_count()

class APIEndpointInfo(BaseModel):
    """单个API端点信息模型"""
    id: str
    api_group_id: str
    database_name: str
    table_name: str
    endpoint: str
    endpoint_url: str
    method: str
    created_at: str

# 动态路由处理函数
async def dynamic_api_handler(request: Request):
    """处理动态生成的API请求"""
    global api_call_count
    api_call_count += 1
    save_api_call_count()
    
    # 获取请求路径
    path = request.url.path
    print(f"Dynamic API handler called for path: {path}")
    
    # 解析路径，提取数据库名和表名
    match = re.match(r"/api/([^/]+)/([^/]+)(/([0-9]+))?", path)
    if not match:
        return JSONResponse(status_code=404, content={"detail": "Not Found"})
    
    database_name = match.group(1)
    table_name = match.group(2)
    record_id = match.group(4)
    
    print(f"Database: {database_name}, Table: {table_name}, ID: {record_id}")
    
    # 直接获取数据库会话
    from src.database.database import SessionLocal
    db = SessionLocal()
    db_session = None
    try:
        # 查找数据库
        database = db.query(DatabaseModel).filter(DatabaseModel.name == database_name).first()
        if not database:
            return JSONResponse(status_code=404, content={"detail": "Database not found"})

        # 创建数据库连接
        # 对于Kingbase数据库，添加GBK编码支持
        connection_string_with_encoding = database.connection_string
        if database.db_type == 'kingbase':
            if '?' in database.connection_string:
                connection_string_with_encoding = database.connection_string + '&client_encoding=GBK'
            else:
                connection_string_with_encoding = database.connection_string + '?client_encoding=GBK'
        
        engine = create_engine(connection_string_with_encoding)
        SessionLocalDB = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db_session = SessionLocalDB()
        
        # 检查表是否存在
        inspector = inspect(engine)
        
        # 处理带 schema 前缀的表名
        schema = None
        if '.' in table_name:
            schema, table_name = table_name.split('.', 1)
        
        # 构建完整的表名（包含schema）
        full_table_name = f"{schema}.{table_name}" if schema else table_name
        
        tables = inspector.get_table_names(schema=schema)
        if table_name not in tables:
            return JSONResponse(status_code=404, content={"detail": f"Table {full_table_name} not found"})
        
        # 根据请求方法处理
        if request.method == "GET":
            if record_id:
                # 获取单个记录
                try:
                    result = db_session.execute(text(f"SELECT * FROM {full_table_name} WHERE id = {record_id}"))
                    row = result.fetchone()
                    if row:
                        # 转换为字典
                        try:
                            # 尝试使用 _asdict() 方法
                            if hasattr(row, '_asdict'):
                                record = row._asdict()
                            # 尝试使用 cursor.description
                            elif result.cursor and result.cursor.description:
                                columns = [desc[0] for desc in result.cursor.description]
                                record = dict(zip(columns, row))
                            # 尝试转换为列表
                            else:
                                record = list(row)

                            # 处理编码和datetime类型
                            record = process_record_encoding(record)

                            return JSONResponse(content=record)
                        except Exception as e:
                            print(f"Error converting row to JSON: {str(e)}")
                            # 最后的 fallback
                            return JSONResponse(content={"data": str(row)})
                    else:
                        return JSONResponse(status_code=404, content={"detail": "Record not found"})
                except Exception as e:
                    return JSONResponse(status_code=500, content={"detail": f"Error: {str(e)}"})
            else:
                # 获取所有记录
                try:
                    result = db_session.execute(text(f"SELECT * FROM {full_table_name}"))
                    rows = result.fetchall()
                    
                    records = []
                    for row in rows:
                        try:
                            # 尝试使用 _asdict() 方法
                            if hasattr(row, '_asdict'):
                                record = row._asdict()
                            # 尝试使用 cursor.description
                            elif result.cursor and result.cursor.description:
                                columns = [desc[0] for desc in result.cursor.description]
                                record = dict(zip(columns, row))
                            # 尝试转换为列表
                            else:
                                record = list(row)

                            # 处理编码和datetime类型
                            record = process_record_encoding(record)

                            records.append(record)
                        except Exception as e:
                            print(f"Error converting row to JSON: {str(e)}")
                            records.append(str(row))
                    
                    return JSONResponse(content=records)
                except Exception as e:
                    return JSONResponse(status_code=500, content={"detail": f"Error: {str(e)}"})
        
        elif request.method == "POST":
            # 创建新记录
            try:
                # 获取请求体
                body = await request.json()
                
                # 构建 INSERT 语句
                columns = ', '.join(body.keys())
                placeholders = ', '.join([f":{key}" for key in body.keys()])
                
                query = text(f"INSERT INTO {full_table_name} ({columns}) VALUES ({placeholders})")
                result = db_session.execute(query, body)
                db_session.commit()
                
                return JSONResponse(status_code=201, content={"id": result.lastrowid, **body})
            except Exception as e:
                return JSONResponse(status_code=500, content={"detail": f"Error: {str(e)}"})
        
        elif request.method == "PUT":
            # 更新记录
            if not record_id:
                return JSONResponse(status_code=400, content={"detail": "Record ID is required"})
            
            try:
                # 获取请求体
                body = await request.json()
                
                # 构建 UPDATE 语句
                set_clause = ', '.join([f"{key} = :{key}" for key in body.keys()])
                query = text(f"UPDATE {full_table_name} SET {set_clause} WHERE id = {record_id}")
                result = db_session.execute(query, body)
                db_session.commit()
                
                if result.rowcount == 0:
                    return JSONResponse(status_code=404, content={"detail": "Record not found"})
                
                return JSONResponse(content={"id": record_id, **body})
            except Exception as e:
                return JSONResponse(status_code=500, content={"detail": f"Error: {str(e)}"})
        
        elif request.method == "DELETE":
            # 删除记录
            if not record_id:
                return JSONResponse(status_code=400, content={"detail": "Record ID is required"})
            
            try:
                result = db_session.execute(text(f"DELETE FROM {full_table_name} WHERE id = {record_id}"))
                db_session.commit()
                
                if result.rowcount == 0:
                    return JSONResponse(status_code=404, content={"detail": "Record not found"})
                
                return JSONResponse(content={"detail": "Record deleted successfully"})
            except Exception as e:
                return JSONResponse(status_code=500, content={"detail": f"Error: {str(e)}"})
        
        else:
            return JSONResponse(status_code=405, content={"detail": "Method not allowed"})
    
    except Exception as e:
        print(f"Error in dynamic_api_handler: {str(e)}")
        return JSONResponse(status_code=500, content={"detail": f"Internal server error: {str(e)}"})
    
    finally:
        if db_session:
            db_session.close()
        db.close()


router = APIRouter()


class APIGenerateRequest(BaseModel):
    """API生成请求模型"""
    database_id: int
    table_name: str
    generate_crud: bool = True


class TableInfo(BaseModel):
    """表信息模型"""
    name: str
    columns: List[Dict[str, Any]]


def get_database_connection(database_id: int, db: Session) -> tuple:
    """获取数据库连接"""
    database = db.query(DatabaseModel).filter(DatabaseModel.id == database_id).first()
    if not database:
        raise HTTPException(status_code=404, detail="Database not found")
    if not database.is_active:
        raise HTTPException(status_code=400, detail="Database is not active")
    
    # 创建数据库引擎
    # 对于人大金仓数据库，使用 Kingbase 专用驱动
    if database.db_type == 'kingbase':
        print(f"Connecting to Kingbase database with connection string: {database.connection_string}")
        
        try:
            import kdb
            print("Kingbase kdb module found")

            match = re.match(r'(postgresql|kingbase)://(.*?):(.*?)@(.*?):(.*?)/(.*)', database.connection_string)
            if not match:
                raise HTTPException(status_code=400, detail="Invalid connection string format")

            db_type, user, password, host, port, dbname = match.groups()
            print(f"Extracted connection params: user={user}, host={host}, port={port}, dbname={dbname}")

            conn = kdb.connect(
                host=host,
                port=port,
                database=dbname,
                user=user,
                password=password
            )
            print("Successfully connected to Kingbase database using kdb")
            conn.close()

            # Use kingbase:// scheme with our registered dialect
            # 添加 client_encoding 参数处理GBK编码
            connection_string_with_encoding = database.connection_string + "?client_encoding=GBK"
            engine = create_engine(
                connection_string_with_encoding,
                execution_options={
                    'isolation_level': 'AUTOCOMMIT'
                },
                echo=True
            )
            print("Successfully created engine with KingbaseDialect and GBK encoding")
        except ImportError:
            print("Kingbase kdb module not found, trying psycopg2...")
            import psycopg2

            match = re.match(r'(postgresql|kingbase)://(.*?):(.*?)@(.*?):(.*?)/(.*)', database.connection_string)
            if not match:
                raise HTTPException(status_code=400, detail="Invalid connection string format")

            db_type, user, password, host, port, dbname = match.groups()
            print(f"Extracted connection params: user={user}, host={host}, port={port}, dbname={dbname}")

            conn = psycopg2.connect(
                host=host,
                port=port,
                dbname=dbname,
                user=user,
                password=password,
                client_encoding='GBK'
            )
            print("Successfully connected to Kingbase database using psycopg2 with GBK encoding")
            conn.close()

            # Use kingbase:// scheme with our registered dialect
            # 添加 client_encoding 参数处理GBK编码
            connection_string_with_encoding = database.connection_string + "?client_encoding=GBK"
            engine = create_engine(
                connection_string_with_encoding,
                execution_options={
                    'isolation_level': 'AUTOCOMMIT'
                },
                echo=True
            )
            print("Successfully created engine with custom Kingbase dialect and GBK encoding")

        except ImportError as e:
            raise HTTPException(status_code=500, detail=f"Required module not installed: {str(e)}")
        except Exception as e:
            print(f"Error connecting to Kingbase database: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Failed to connect to database: {str(e)}")
    else:
        engine = create_engine(database.connection_string)
    
    # 创建会话
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db_session = SessionLocal()
    
    return engine, db_session, database


def get_table_schema(engine, table_name: str) -> Dict[str, Any]:
    """获取表结构"""
    inspector = inspect(engine)
    
    # 处理带 schema 前缀的表名
    schema = None
    if '.' in table_name:
        schema, table_name = table_name.split('.', 1)
    
    # 检查表是否存在
    tables = inspector.get_table_names(schema=schema)
    if table_name not in tables:
        raise HTTPException(status_code=404, detail=f"Table {table_name} not found")
    
    columns = []
    for column in inspector.get_columns(table_name, schema=schema):
        columns.append({
            "name": column["name"],
            "type": str(column["type"]),
            "nullable": column["nullable"],
            "default": column["default"]
        })
    
    return {
        "name": table_name,
        "columns": columns
    }


def decode_string_value(value, default_encoding='gbk'):
    """安全地解码字符串值，处理各种编码问题"""
    if value is None:
        return ''
    try:
        if isinstance(value, bytes):
            try:
                return value.decode(default_encoding)
            except UnicodeDecodeError:
                try:
                    return value.decode('utf-8')
                except UnicodeDecodeError:
                    return value.decode('latin-1', errors='replace')
        elif isinstance(value, str):
            return value
        else:
            return str(value)
    except Exception as e:
        print(f"Error decoding value {value}: {str(e)}")
        return str(value)

def process_record_encoding(record):
    """处理记录中的编码问题，确保可以正确序列化为JSON"""
    import datetime
    if isinstance(record, dict):
        processed = {}
        for key, value in record.items():
            if isinstance(value, bytes):
                processed[key] = decode_string_value(value)
            elif isinstance(value, datetime.datetime):
                processed[key] = value.isoformat()
            elif isinstance(value, datetime.date):
                processed[key] = value.isoformat()
            elif isinstance(value, dict):
                processed[key] = process_record_encoding(value)
            elif isinstance(value, list):
                processed[key] = [process_record_encoding(item) for item in value]
            else:
                processed[key] = value
        return processed
    elif isinstance(record, list):
        return [process_record_encoding(item) for item in record]
    elif isinstance(record, bytes):
        return decode_string_value(record)
    else:
        return record


@router.get("/tables/{database_id}")
async def get_tables(
    database_id: int,
    db: Session = Depends(get_db)
) -> List[str]:
    """获取数据库中的所有表"""
    try:
        print(f"=== Getting tables for database_id: {database_id}")
        engine, db_session, database = get_database_connection(database_id, db)
        print(f"=== Connected to database: {database.name}, db_type: {database.db_type}")
        try:
            # 对于人大金仓数据库，使用直接 SQL 查询获取表列表
            if database.db_type == 'kingbase':
                try:
                    # 首先查询当前数据库名称
                    db_name_result = db_session.execute(text("SELECT current_database()"))
                    current_db = db_name_result.fetchone()[0]
                    print(f"Connected to database: {current_db}")
                    
                    # 尝试多种方式查询表
                    tables = []
                    
                    # 方法 1: 尝试使用 MySQL 兼容模式的查询（information_schema.tables）
                    try:
                        print("Trying MySQL-compatible query (information_schema.tables)...")
                        query = text("SELECT table_schema, table_name FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog', 'information_schema') AND table_type = 'BASE TABLE' ORDER BY table_schema, table_name")
                        print(f"Executing query: {query}")
                        result = db_session.execute(query)
                        rows = result.fetchall()
                        print(f"Query returned {len(rows)} rows")
                        for row in rows:
                            print(f"Row: {row}")
                            schema_name = decode_string_value(row[0])
                            table_name = decode_string_value(row[1])
                            
                            # 如果 schema 不是 public，添加 schema 前缀
                            if schema_name and schema_name != 'public':
                                table_full_name = f"{schema_name}.{table_name}"
                            else:
                                table_full_name = table_name
                            tables.append(table_full_name)
                            print(f"Added table: {table_full_name}")
                        print(f"Found {len(tables)} tables using information_schema.tables")
                    except Exception as e1:
                        print(f"Error using information_schema.tables: {str(e1)}")
                        import traceback
                        traceback.print_exc()
                    
                    # 方法 2: 尝试使用 pg_tables
                    if not tables:
                        try:
                            print("Trying PostgreSQL query (pg_tables)...")
                            result = db_session.execute(text("""
                                SELECT schemaname, tablename FROM pg_tables 
                                WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
                                ORDER BY schemaname, tablename
                            """))
                            
                            for row in result:
                                schema_name = decode_string_value(row[0])
                                table_name = decode_string_value(row[1])
                                
                                # 如果 schema 不是 public，添加 schema 前缀
                                if schema_name and schema_name != 'public':
                                    tables.append(f"{schema_name}.{table_name}")
                                else:
                                    tables.append(table_name)
                            print(f"Found {len(tables)} tables using pg_tables")
                        except Exception as e2:
                            print(f"Error using pg_tables: {str(e2)}")
                    
                    # 方法 3: 尝试直接查询指定 schema 'liudingjian'
                    if not tables:
                        try:
                            print("Trying direct query on 'liudingjian' schema...")
                            result = db_session.execute(text("""
                                SELECT table_name FROM information_schema.tables 
                                WHERE table_schema = 'liudingjian'
                                AND table_type = 'BASE TABLE'
                                ORDER BY table_name
                            """))
                            
                            for row in result:
                                table_name = decode_string_value(row[0])
                                tables.append(f"liudingjian.{table_name}")
                            print(f"Found {len(tables)} tables in 'liudingjian' schema")
                        except Exception as e3:
                            print(f"Error querying 'liudingjian' schema: {str(e3)}")
                    
                    # 方法 4: 尝试使用 inspect
                    if not tables:
                        try:
                            print("Trying SQLAlchemy inspect...")
                            inspector = inspect(engine)
                            # 获取所有 schema
                            schemas = inspector.get_schema_names()
                            print(f"Found schemas using inspect: {schemas}")
                            
                            # 遍历所有 schema，获取每个 schema 中的表
                            for schema in schemas:
                                if schema in ['pg_catalog', 'information_schema']:
                                    continue
                                try:
                                    schema_tables = inspector.get_table_names(schema=schema)
                                    print(f"Found {len(schema_tables)} tables in schema {schema}: {schema_tables}")
                                    for table_name in schema_tables:
                                        tables.append(f"{schema}.{table_name}")
                                except Exception as e4:
                                    print(f"Error getting tables for schema {schema}: {str(e4)}")
                            
                            # 如果还是没有表，尝试获取默认 schema 的表
                            if not tables:
                                default_tables = inspector.get_table_names()
                                print(f"Found {len(default_tables)} tables in default schema: {default_tables}")
                                tables.extend(default_tables)
                        except Exception as e4:
                            print(f"Error using inspect: {str(e4)}")
                    
                    # 方法 5: 尝试列出所有 schema
                    if not tables:
                        try:
                            print("Trying to list all schemas...")
                            result = db_session.execute(text("""
                                SELECT schema_name FROM information_schema.schemata
                                WHERE schema_name NOT IN ('pg_catalog', 'information_schema')
                                ORDER BY schema_name
                            """))
                            schemas = []
                            for row in result:
                                schema_name = decode_string_value(row[0])
                                schemas.append(schema_name)
                            print(f"Found schemas: {schemas}")
                            
                            # 尝试查询每个 schema 中的表
                            for schema in schemas:
                                try:
                                    print(f"Trying to query tables in schema: {schema}")
                                    result = db_session.execute(text(f"""
                                        SELECT table_name FROM information_schema.tables 
                                        WHERE table_schema = '{schema}'
                                        AND table_type = 'BASE TABLE'
                                        ORDER BY table_name
                                    """))
                                    for row in result:
                                        table_name = decode_string_value(row[0])
                                        tables.append(f"{schema}.{table_name}")
                                    print(f"Found {len(tables)} tables in schema {schema}")
                                except Exception as e5:
                                    print(f"Error querying schema {schema}: {str(e5)}")
                        except Exception as e6:
                            print(f"Error listing schemas: {str(e6)}")
                    
                    # 方法 6: 尝试直接查询 liudingjian 模式下的 liudingjian 表
                    if not tables:
                        try:
                            print("Trying direct query for liudingjian.liudingjian table...")
                            # 尝试查询 liudingjian 表是否存在
                            result = db_session.execute(text("""
                                SELECT 1 FROM information_schema.tables 
                                WHERE table_schema = 'liudingjian' AND table_name = 'liudingjian'
                            """))
                            if result.fetchone():
                                tables.append("liudingjian.liudingjian")
                                print("Found liudingjian.liudingjian table")
                        except Exception as e7:
                            print(f"Error querying liudingjian.liudingjian table: {str(e7)}")
                    
                    print(f"Total tables found: {len(tables)}")
                    return tables
                except Exception as e:
                    print(f"Error querying Kingbase tables: {str(e)}")
                    return []
            else:
                inspector = inspect(engine)
                tables = inspector.get_table_names()
                print(f"Successfully retrieved tables from database {database.name}: {tables}")
                return tables
        finally:
            db_session.close()
    except Exception as e:
        print(f"Error retrieving tables: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve tables: {str(e)}")


@router.get("/schema/{database_id}/{table_name}", response_model=TableInfo)
async def get_table_schema_endpoint(
    database_id: int,
    table_name: str,
    db: Session = Depends(get_db)
) -> TableInfo:
    """获取表结构"""
    try:
        engine, db_session, database = get_database_connection(database_id, db)
        try:
            schema = get_table_schema(engine, table_name)
            return TableInfo(**schema)
        finally:
            db_session.close()
    except Exception as e:
        print(f"Error retrieving table schema: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve table schema: {str(e)}")


@router.post("/generate")
async def generate_api(
    request: APIGenerateRequest,
    db: Session = Depends(get_db)
):
    """生成API端点"""
    try:
        # 确保GeneratedAPI表存在
        from src.database.database import engine as main_engine
        Base.metadata.create_all(bind=main_engine)
        
        print(f"Generate API request received: database_id={request.database_id}, table_name={request.table_name}, generate_crud={request.generate_crud}")
        # 检查数据库是否存在
        database = db.query(DatabaseModel).filter(DatabaseModel.id == request.database_id).first()
        print(f"Database found: {database}")
        # 获取数据库连接
        db_engine, db_session, database = get_database_connection(request.database_id, db)
        
        try:
            # 检查表是否存在
            inspector = inspect(db_engine)
            
            # 处理带 schema 前缀的表名
            schema = None
            table_name = request.table_name
            if '.' in table_name:
                schema, table_name = table_name.split('.', 1)
            
            tables = inspector.get_table_names(schema=schema)
            if table_name not in tables:
                raise HTTPException(status_code=404, detail=f"Table {request.table_name} not found")
            
            # 获取表结构
            table_schema = get_table_schema(db_engine, request.table_name)
            
            # 生成API ID
            import uuid
            from datetime import datetime
            api_id = str(uuid.uuid4())[:8]
            
            # 构建API端点信息
            base_path = f"/api/{database.name}/{request.table_name}"
            base_url = f"http://localhost:8000{base_path}"
            endpoints = []
            endpoint_urls = []
            endpoint_methods = []
            
            if request.generate_crud:
                endpoints = [
                    f"GET {base_path} - 获取所有记录",
                    f"GET {base_path}/{{id}} - 获取单个记录",
                    f"POST {base_path} - 创建记录",
                    f"PUT {base_path}/{{id}} - 更新记录",
                    f"DELETE {base_path}/{{id}} - 删除记录"
                ]
                endpoint_urls = [
                    f"GET {base_url}",
                    f"GET {base_url}/{{id}}",
                    f"POST {base_url}",
                    f"PUT {base_url}/{{id}}",
                    f"DELETE {base_url}/{{id}}"
                ]
                endpoint_methods = ["GET", "GET", "POST", "PUT", "DELETE"]
            
            # 存储每个API端点（每个端点有独立的ID）
            for i, endpoint in enumerate(endpoints):
                endpoint_id = str(uuid.uuid4())[:8]
                endpoint_info = {
                    "id": endpoint_id,
                    "api_group_id": api_id,
                    "database_name": database.name,
                    "table_name": request.table_name,
                    "endpoint": endpoint,
                    "endpoint_url": endpoint_urls[i],
                    "method": endpoint_methods[i],
                    "created_at": datetime.now().isoformat()
                }
                generated_apis[endpoint_id] = endpoint_info
                
                # 保存到数据库
                db_api = GeneratedAPI(
                    api_group_id=api_id,
                    database_name=database.name,
                    table_name=request.table_name,
                    endpoint=endpoint,
                    endpoint_url=endpoint_urls[i],
                    method=endpoint_methods[i],
                    created_at=datetime.now()
                )
                db.add(db_api)
                db.commit()
                db.refresh(db_api)
                # 更新ID为数据库中的ID
                endpoint_info["id"] = str(db_api.id)
                generated_apis[str(db_api.id)] = endpoint_info
            
            # 记录活动日志
            from src.api.endpoints.auth import add_activity_log
            add_activity_log(db, "api_generate", "生成了新API", f"{request.table_name}表 - CRUD接口")
            
            print(f"Generated {len(endpoints)} API endpoints with group ID: {api_id}")
            
            return {
                "success": True,
                "message": "API端点生成成功",
                "api_id": api_id,
                "endpoints": endpoints,
                "endpoint_urls": endpoint_urls,
                "schema": table_schema
            }
            
        finally:
            db_session.close()
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error generating API: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate API: {str(e)}")


@router.get("/databases")
async def get_databases(db: Session = Depends(get_db)):
    """Get all databases"""
    try:
        databases = db.query(DatabaseModel).all()
        print(f"Found {len(databases)} databases")
        return [{
            "id": db.id,
            "name": db.name,
            "db_type": db.db_type,
            "is_active": db.is_active
        } for db in databases]
    except Exception as e:
        print(f"Error getting databases: {e}")
        raise HTTPException(status_code=500, detail=f"Error getting databases: {e}")


@router.post("/test-post")
async def test_post_endpoint(request: dict):
    """Test post endpoint"""
    print(f"Test post request received: {request}")
    return {"message": "Test post endpoint working", "request": request}


@router.get("/generated")
async def get_generated_apis(
    db: Session = Depends(get_db)
) -> List[APIEndpointInfo]:
    """获取所有生成的API端点"""
    try:
        # 从数据库获取API端点
        db_apis = db.query(GeneratedAPI).all()
        apis = []
        for api in db_apis:
            api_info = APIEndpointInfo(
                id=str(api.id),
                api_group_id=api.api_group_id,
                database_name=api.database_name,
                table_name=api.table_name,
                endpoint=api.endpoint,
                endpoint_url=api.endpoint_url,
                method=api.method,
                created_at=api.created_at.isoformat() if api.created_at else datetime.now().isoformat()
            )
            apis.append(api_info)
            # 更新内存缓存
            generated_apis[str(api.id)] = {
                "id": str(api.id),
                "api_group_id": api.api_group_id,
                "database_name": api.database_name,
                "table_name": api.table_name,
                "endpoint": api.endpoint,
                "endpoint_url": api.endpoint_url,
                "method": api.method,
                "created_at": api.created_at.isoformat() if api.created_at else datetime.now().isoformat()
            }
        print(f"Retrieved {len(apis)} APIs from database")
        return apis
    except Exception as e:
        print(f"Error retrieving generated APIs: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve generated APIs: {str(e)}")


@router.delete("/generated/{api_id}")
async def delete_generated_api(
    api_id: str,
    db: Session = Depends(get_db)
):
    """删除生成的API端点"""
    try:
        if api_id not in generated_apis:
            raise HTTPException(status_code=404, detail="API not found")
        
        # 从内存中删除
        del generated_apis[api_id]
        
        # 从数据库中删除
        db_api = db.query(GeneratedAPI).filter(GeneratedAPI.id == int(api_id)).first()
        if db_api:
            db.delete(db_api)
            db.commit()
        
        return {
            "success": True,
            "message": "API端点删除成功"
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error deleting API: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete API: {str(e)}")


@router.get("/calls")
async def get_api_call_count():
    """获取API调用次数统计"""
    global api_call_count
    print(f"API call count requested: {api_call_count}")
    return {"count": api_call_count}