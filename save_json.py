import requests
import json
import time

URL = "http://127.0.0.1/VirtualRadar/AircraftList.json"

while True:
    try:
        data = requests.get(URL).json()

        with open("aircraft.json", "w") as f:
            json.dump(data, f, indent=4)

        print("aircraft.json updated")

    except Exception as e:
        print("Error:", e)

    time.sleep(5)