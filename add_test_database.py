import sqlite3

# 连接到SQLite数据库
conn = sqlite3.connect('dbapi.db')
cursor = conn.cursor()

# 插入一个SQLite测试数据库
cursor.execute("""
    INSERT INTO databases (name, connection_string, db_type, is_active)
    VALUES (?, ?, ?, ?)
""", ('测试数据库', 'sqlite:///./test.db', 'sqlite', 1))

# 提交更改
conn.commit()

# 关闭连接
conn.close()

print("测试数据库添加成功！")