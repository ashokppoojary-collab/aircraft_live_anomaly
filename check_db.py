import sqlite3

conn = sqlite3.connect("aircraft.db")
cur = conn.cursor()

cur.execute("SELECT COUNT(*) FROM aircraft")
count = cur.fetchone()[0]

print("Total rows in aircraft table:", count)

conn.close()
