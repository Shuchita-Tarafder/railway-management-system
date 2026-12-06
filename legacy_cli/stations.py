from db import get_connection

def add_station(station_name,city):
    conn=get_connection()
    if conn:
        cursor=conn.cursor()
        query="INSERT INTO stations(station_name,city) VALUES(%s,%s)"
        cursor.execute(query,(station_name,city))
        conn.commit()
        print(f"Station '{station_name}' added successfully!")
        cursor.close()
        conn.close()

def list_stations():
    conn=get_connection()
    if conn:
        cursor=conn.cursor()
        cursor.execute("SELECT station_id,station_name,city FROM stations")
        rows=cursor.fetchall()
        for row in rows:
            print(f"ID:{row[0]},Name:{row[1]},City:{row[2]}")
        cursor.close()
        conn.close()


