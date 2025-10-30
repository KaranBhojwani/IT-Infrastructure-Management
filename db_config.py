import mysql.connector

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",      # change if needed
        user="root",           # your MySQL username
        password="***REMOVED***",           # your MySQL password
        database="itim"        # name of your DB
    )
