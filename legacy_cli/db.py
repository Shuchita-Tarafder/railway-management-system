import mysql.connector

def get_connection():
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="Admin@-123",
            database="railway_db"
        )

        if conn.is_connected():
            print("Successfully connected to MySQL Server!")
            print("Database:", conn.database)
            return conn

        return None

    except mysql.connector.Error as err:
        print("Connection failed:", err)
        return None