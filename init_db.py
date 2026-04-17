import sqlite3

conn = sqlite3.connect("aircraft.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS aircraft (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    icao TEXT,
    callsign TEXT,
    latitude REAL,
    longitude REAL,
    altitude REAL,
    speed REAL,
    heading REAL,
    timestamp TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS anomalies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    icao TEXT,
    callsign TEXT,
    latitude REAL,
    longitude REAL,
    altitude REAL,
    speed REAL,
    heading REAL,
    timestamp TEXT,
    reconstruction_error REAL
)
""")

conn.commit()
conn.close()

print("Database and tables created successfully.")