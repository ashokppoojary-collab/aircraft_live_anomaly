import sqlite3
import pandas as pd
import numpy as np
import joblib
from tensorflow.keras.models import load_model

DB_FILE = "aircraft.db"

model = load_model("ann_anomaly_model.h5", compile=False)
scaler = joblib.load("scaler.pkl")

conn = sqlite3.connect(DB_FILE)

query = """
SELECT id, icao, callsign, latitude, longitude, altitude, speed, heading, timestamp
FROM aircraft
ORDER BY id DESC
LIMIT 200
"""

df = pd.read_sql_query(query, conn)

if len(df) == 0:
    print("No data found.")
    conn.close()
    exit()

features = ["latitude", "longitude", "altitude", "speed", "heading"]
X = df[features].values
X_scaled = scaler.transform(X)

X_pred = model.predict(X_scaled)
errors = np.mean(np.power(X_scaled - X_pred, 2), axis=1)

# simple threshold, adjust after testing
threshold = 0.03

df["reconstruction_error"] = errors
anomalies = df[df["reconstruction_error"] > threshold]

cur = conn.cursor()

for _, row in anomalies.iterrows():
    cur.execute("""
        INSERT INTO anomalies
        (icao, callsign, latitude, longitude, altitude, speed, heading, timestamp, reconstruction_error)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        row["icao"], row["callsign"], row["latitude"], row["longitude"],
        row["altitude"], row["speed"], row["heading"], row["timestamp"],
        row["reconstruction_error"]
    ))

conn.commit()
conn.close()

print("Detected anomalies:", len(anomalies))
print(anomalies[["icao", "callsign", "altitude", "speed", "heading", "reconstruction_error"]])