from app.db.db import get_connection

conn = get_connection()
print("✅ 연결 성공:", conn)
conn.close()
