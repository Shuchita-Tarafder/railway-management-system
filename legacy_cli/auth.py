from db import get_connection
import hashlib
import sqlite3

def register_user(full_name,phone,email,password):
    conn=get_connection()
    if conn:
        cursor=conn.cursor()
        query="""
        INSERT INTO users(full_name,phone,email,password) 
        VALUES(%s,%s,%s,%s)"""
        cursor.execute(query,(full_name,phone,email,password))
        conn.commit()
        print("User registered successfully!!")
        cursor.close()
        conn.close()

def login_user(email,password):
    conn=get_connection()
    if conn:
        cursor=conn.cursor()
        query="""
        SELECT user_id 
        FROM users
        WHERE email=%s AND password=%s"""
        cursor.execute(query,(email,password))
        result=cursor.fetchone()
        cursor.close()
        conn.close()
        if result:
            print("\nLogin successfull!!!\n")
            return result[0]
        else:
            print("\nInvalid email or password!!")
            return None
        
def change_password(user_id,old_password,new_password):
    conn=get_connection()
    if conn:
        cursor=conn.cursor()
        #Check old password
        cursor.execute("""
                    SELECT password
                    FROM users
                    WHERE user_id=%s""",(user_id,))
        result=cursor.fetchone()
        if not result:
            print("\nUser not found!")
            cursor.close()
            conn.close()
            return 
        if result[0]!=old_password:
            print("\nOld password is incorrect!")
            cursor.close()
            conn.close()
            return
        #Update password
        cursor.execute("""
                    UPDATE users
                    SET password=%s
                    WHERE user_id=%s""",(new_password,user_id))
        conn.commit()
        print("Password changed successfully!!")

        cursor.close()
        conn.close()

def logout():
    print("Logged out successfully!!")
    return None


        
