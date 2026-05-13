import sqlite3

# 连接到SQLite数据库
conn = sqlite3.connect('dbapi.db')
cursor = conn.cursor()

# 检查databases表是否存在
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='databases';")
table_exists = cursor.fetchone()

if table_exists:
    print("databases表存在")
    # 检查databases表中的记录
    cursor.execute("SELECT * FROM databases;")
    records = cursor.fetchall()
    print(f"databases表中有 {len(records)} 条记录")
    for record in records:
        print(record)
else:
    print("databases表不存在")

# 关闭连接
conn.close()