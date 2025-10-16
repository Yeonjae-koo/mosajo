import os
import pymysql
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    unix_socket = os.getenv("MYSQL_UNIX_SOCKET")
    if unix_socket:
        return pymysql.connect(
            #host=os.getenv("MYSQL_HOST"),
            #port=int(os.getenv("MYSQL_PORT", 3306)),
            user=os.getenv("MYSQL_USER"),
            password=os.getenv("MYSQL_PASSWORD"),
            database=os.getenv("MYSQL_DB"),
            unix_socket=unix_socket,
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True
        )

