# DBApi API文档

## 认证相关API

### 注册用户

**POST /api/auth/register**

注册新用户。

**请求体**：
```json
{
  "username": "string",
  "email": "string",
  "password": "string"
}
```

**响应**：
```json
{
  "id": 1,
  "username": "string",
  "email": "string",
  "is_active": true,
  "is_superuser": false
}
```

### 用户登录

**POST /api/auth/token**

用户登录获取访问令牌。

**请求体**：
```form
username: string
password: string
```

**响应**：
```json
{
  "access_token": "string",
  "token_type": "bearer"
}
```

### 获取当前用户信息

**GET /api/auth/me**

获取当前登录用户的信息。

**请求头**：
```
Authorization: Bearer <access_token>
```

**响应**：
```json
{
  "id": 1,
  "username": "string",
  "email": "string",
  "is_active": true,
  "is_superuser": false
}
```

## 数据库管理API

### 创建数据库配置

**POST /api/databases/**

创建新的数据库连接配置。

**请求头**：
```
Authorization: Bearer <access_token>
```

**请求体**：
```json
{
  "name": "string",
  "connection_string": "string",
  "db_type": "string"  // postgres, mysql, sqlite
}
```

**响应**：
```json
{
  "id": 1,
  "name": "string",
  "connection_string": "string",
  "db_type": "string",
  "is_active": true
}
```

### 获取数据库列表

**GET /api/databases/**

获取所有数据库连接配置。

**请求头**：
```
Authorization: Bearer <access_token>
```

**响应**：
```json
[
  {
    "id": 1,
    "name": "string",
    "connection_string": "string",
    "db_type": "string",
    "is_active": true
  }
]
```

### 获取数据库详情

**GET /api/databases/{database_id}**

获取指定数据库连接配置的详情。

**请求头**：
```
Authorization: Bearer <access_token>
```

**响应**：
```json
{
  "id": 1,
  "name": "string",
  "connection_string": "string",
  "db_type": "string",
  "is_active": true
}
```

### 更新数据库配置

**PUT /api/databases/{database_id}**

更新指定数据库连接配置。

**请求头**：
```
Authorization: Bearer <access_token>
```

**请求体**：
```json
{
  "name": "string",
  "connection_string": "string",
  "db_type": "string",
  "is_active": true
}
```

**响应**：
```json
{
  "id": 1,
  "name": "string",
  "connection_string": "string",
  "db_type": "string",
  "is_active": true
}
```

### 删除数据库配置

**DELETE /api/databases/{database_id}**

删除指定数据库连接配置。

**请求头**：
```
Authorization: Bearer <access_token>
```

**响应**：
```json
{
  "message": "Database deleted successfully"
}
```

## API生成相关API

### 获取数据库表列表

**GET /api/generate/tables/{database_id}**

获取指定数据库中的所有表。

**请求头**：
```
Authorization: Bearer <access_token>
```

**响应**：
```json
[
  "table1",
  "table2"
]
```

### 获取表结构

**GET /api/generate/schema/{database_id}/{table_name}**

获取指定表的结构信息。

**请求头**：
```
Authorization: Bearer <access_token>
```

**响应**：
```json
{
  "name": "table_name",
  "columns": [
    {
      "name": "column1",
      "type": "string",
      "nullable": true,
      "default": null
    }
  ]
}
```

### 生成API

**POST /api/generate/generate**

为指定表生成API接口。

**请求头**：
```
Authorization: Bearer <access_token>
```

**请求体**：
```json
{
  "database_id": 1,
  "table_name": "string",
  "enable_crud": true
}
```

**响应**：
```json
{
  "message": "API generated successfully for table table_name",
  "endpoints": [
    "GET /api/db_name/table_name",
    "GET /api/db_name/table_name/{id}",
    "POST /api/db_name/table_name",
    "PUT /api/db_name/table_name/{id}",
    "DELETE /api/db_name/table_name/{id}"
  ]
}
```

### 执行自定义SQL

**POST /api/generate/execute-sql**

执行自定义SQL查询。

**请求头**：
```
Authorization: Bearer <access_token>
```

**请求体**：
```json
{
  "database_id": 1,
  "sql": "SELECT * FROM table_name"
}
```

**响应**：
```json
{
  "columns": ["column1", "column2"],
  "rows": [
    ["value1", "value2"]
  ]
}
```

## API密钥管理API

### 创建API密钥

**POST /api/api-keys/**

创建新的API密钥。

**请求头**：
```
Authorization: Bearer <access_token>
```

**响应**：
```json
{
  "id": 1,
  "key": "string",
  "user_id": 1,
  "is_active": true
}
```

### 获取API密钥列表

**GET /api/api-keys/**

获取当前用户的所有API密钥。

**请求头**：
```
Authorization: Bearer <access_token>
```

**响应**：
```json
[
  {
    "id": 1,
    "key": "string",
    "user_id": 1,
    "is_active": true
  }
]
```

### 启用/禁用API密钥

**PUT /api/api-keys/{api_key_id}/toggle**

切换API密钥的启用状态。

**请求头**：
```
Authorization: Bearer <access_token>
```

**响应**：
```json
{
  "message": "API key enabled successfully",
  "api_key": {
    "id": 1,
    "key": "string",
    "user_id": 1,
    "is_active": true
  }
}
```

### 删除API密钥

**DELETE /api/api-keys/{api_key_id}**

删除指定的API密钥。

**请求头**：
```
Authorization: Bearer <access_token>
```

**响应**：
```json
{
  "message": "API key deleted successfully"
}
```
