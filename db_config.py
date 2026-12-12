import os
import mysql.connector
from mysql.connector import Error

def get_db_connection():
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password=os.getenv("DB_PASSWORD", ""),
            database="itim",
            autocommit=True  # ✅ Ensures queries commit immediately
        )
        return conn
    except Error as e:
        print(f"Database connection error: {e}")
        return None