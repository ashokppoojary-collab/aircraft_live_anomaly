import sqlite3
import pandas as pd
import numpy as np
import joblib
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, Dense

DB_FILE = "aircraft.db"

conn = sqlite3.connect(DB_FILE)

query = """
SELECT latitude, longitude, altitude, speed, heading
FROM aircraft
WHERE latitude IS NOT NULL
AND longitude IS NOT NULL
AND altitude IS NOT NULL
AND speed IS NOT NULL
AND heading IS NOT NULL
"""

df = pd.read_sql_query(query, conn)
conn.close()

df = df.dropna().drop_duplicates()

X = df[["latitude", "longitude", "altitude", "speed", "heading"]].values

scaler = MinMaxScaler()
X_scaled = scaler.fit_transform(X)

X_train, X_test = train_test_split(X_scaled, test_size=0.2, random_state=42)

input_dim = X_train.shape[1]

input_layer = Input(shape=(input_dim,))
encoded = Dense(8, activation="relu")(input_layer)
encoded = Dense(4, activation="relu")(encoded)
decoded = Dense(8, activation="relu")(encoded)
decoded = Dense(input_dim, activation="sigmoid")(decoded)

model = Model(inputs=input_layer, outputs=decoded)
model.compile(optimizer="adam", loss="mse")

model.fit(
    X_train, X_train,
    epochs=30,
    batch_size=32,
    validation_data=(X_test, X_test),
    verbose=1
)

model.save("ann_anomaly_model.h5")
joblib.dump(scaler, "scaler.pkl")

print("Model saved as ann_anomaly_model.h5")
print("Scaler saved as scaler.pkl")