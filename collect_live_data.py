import requests
import sqlite3
import time
from datetime import datetime

URL = "http://127.0.0.1/VirtualRadar/AircraftList.json"
DB_FILE = "aircraft.db"

def save_data():
    try:
        data = requests.get(URL).json()
        aircraft_list = data.get("acList", [])

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()

        inserted = 0

        for ac in aircraft_list:
            icao = ac.get("Icao")
            latitude = ac.get("Lat")
            longitude = ac.get("Long")
            altitude = ac.get("Alt")
            speed = ac.get("Spd")
            heading = ac.get("Trak")
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if latitude is None or longitude is None:
                continue
            if altitude is None or speed is None or heading is None:
                continue

            cur.execute("""
                INSERT INTO aircraft
                (icao, callsign, latitude, longitude, altitude, speed, heading, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (icao, "", latitude, longitude, altitude, speed, heading, timestamp))

            inserted += 1

        conn.commit()
        conn.close()

        print("Inserted:", inserted)

    except Exception as e:
        print("Error:", e)

while True:
    save_data()
    time.sleep(5)