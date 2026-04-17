import sqlite3
import pandas as pd
import streamlit as st
import pydeck as pdk
import urllib.parse

DB_FILE = "aircraft.db"

st.set_page_config(page_title="Aircraft Anomaly Dashboard", layout="wide")
st.title("Live Aircraft Anomaly Detection Dashboard")
st.caption("Real-time aircraft positions with anomaly highlighting. Refresh the page every few seconds to see new data.")

# -----------------------------
# Helper: create SVG plane icon
# -----------------------------
def make_plane_icon(color_hex: str):
    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
      <g transform="translate(32,32)">
        <path d="M 0 -28
                 L 7 -6
                 L 24 0
                 L 24 5
                 L 7 3
                 L 7 22
                 L 13 26
                 L 13 30
                 L 0 26
                 L -13 30
                 L -13 26
                 L -7 22
                 L -7 3
                 L -24 5
                 L -24 0
                 L -7 -6
                 Z"
              fill="{color_hex}"
              stroke="white"
              stroke-width="2"
              stroke-linejoin="round"/>
      </g>
    </svg>
    """
    return {
        "url": "data:image/svg+xml;charset=utf-8," + urllib.parse.quote(svg),
        "width": 64,
        "height": 64,
        "anchorY": 32,
    }

NORMAL_ICON = make_plane_icon("#00E5FF")   # cyan
ANOM_ICON = make_plane_icon("#FF2D2D")     # red

# -----------------------------
# Load data
# -----------------------------
conn = sqlite3.connect(DB_FILE)

live_df = pd.read_sql_query("""
SELECT icao, callsign, latitude, longitude, altitude, speed, heading, timestamp
FROM aircraft
ORDER BY id DESC
LIMIT 300
""", conn)

anom_df = pd.read_sql_query("""
SELECT icao, callsign, latitude, longitude, altitude, speed, heading, timestamp, reconstruction_error
FROM anomalies
ORDER BY id DESC
LIMIT 100
""", conn)

conn.close()

# -----------------------------
# Clean data
# -----------------------------
for df in [live_df, anom_df]:
    if "callsign" in df.columns:
        df["callsign"] = df["callsign"].fillna("").astype(str).str.strip()
    if "heading" in df.columns:
        df["heading"] = pd.to_numeric(df["heading"], errors="coerce").fillna(0)

# -----------------------------
# Metrics
# -----------------------------
col1, col2, col3 = st.columns(3)
col1.metric("Live Aircraft", len(live_df))
col2.metric("Anomalies", len(anom_df))
col3.metric("Unique ICAO", live_df["icao"].nunique() if len(live_df) > 0 else 0)

# -----------------------------
# Tables
# -----------------------------
left_col, right_col = st.columns([1.2, 1])

with left_col:
    st.subheader("Latest Live Aircraft Data")
    st.dataframe(live_df, use_container_width=True, height=300)

with right_col:
    st.subheader("Latest Detected Anomalies")
    st.dataframe(anom_df, use_container_width=True, height=300)

# -----------------------------
# Map preparation
# -----------------------------
st.markdown("### Live Aircraft Map")
st.markdown("✈ Cyan = Normal aircraft | ✈ Red = Anomaly aircraft")

# -----------------------------
# Keep only latest aircraft (NO duplicates)
# -----------------------------

live_points = live_df.dropna(subset=["latitude", "longitude"]).copy()
anom_points = anom_df.dropna(subset=["latitude", "longitude"]).copy()

# sort by latest time
live_points = live_points.sort_values("timestamp", ascending=False)
anom_points = anom_points.sort_values("timestamp", ascending=False)

# keep only latest record per ICAO
live_points = live_points.drop_duplicates(subset=["icao"], keep="first")
anom_points = anom_points.drop_duplicates(subset=["icao"], keep="first")

# remove anomaly aircraft from normal list
live_points = live_points[~live_points["icao"].isin(anom_points["icao"])]

# newest first
if "timestamp" in live_points.columns:
    live_points = live_points.sort_values("timestamp", ascending=False)

if "timestamp" in anom_points.columns:
    anom_points = anom_points.sort_values("timestamp", ascending=False)

# latest row only per aircraft
if "icao" in live_points.columns:
    live_points = live_points.drop_duplicates(subset=["icao"], keep="first")

if "icao" in anom_points.columns:
    anom_points = anom_points.drop_duplicates(subset=["icao"], keep="first")

# remove anomaly ICAO from normal layer
if len(anom_points) > 0 and "icao" in live_points.columns and "icao" in anom_points.columns:
    live_points = live_points[~live_points["icao"].isin(anom_points["icao"])]

# safe heading
if "heading" not in live_points.columns:
    live_points["heading"] = 0
live_points["heading"] = pd.to_numeric(live_points["heading"], errors="coerce").fillna(0)

if "heading" not in anom_points.columns:
    anom_points["heading"] = 0
anom_points["heading"] = pd.to_numeric(anom_points["heading"], errors="coerce").fillna(0)

# attach icon data
if len(live_points) > 0:
    live_points["icon_data"] = [NORMAL_ICON] * len(live_points)

if len(anom_points) > 0:
    anom_points["icon_data"] = [ANOM_ICON] * len(anom_points)

layers = []

# normal aircraft icon layer
if len(live_points) > 0:
    layers.append(
        pdk.Layer(
            "IconLayer",
            data=live_points,
            get_icon="icon_data",
            get_position=["longitude", "latitude"],
            get_size=5,
            size_scale=6,
            get_angle="heading",
            pickable=True,
        )
    )

# anomaly aircraft icon layer
if len(anom_points) > 0:
    layers.append(
        pdk.Layer(
            "IconLayer",
            data=anom_points,
            get_icon="icon_data",
            get_position=["longitude", "latitude"],
            get_size=6,
            size_scale=7,
            get_angle="heading",
            pickable=True,
        )
    )

    # red glow for anomaly aircraft
    layers.append(
        pdk.Layer(
            "ScatterplotLayer",
            data=anom_points,
            get_position=["longitude", "latitude"],
            get_radius=3500,
            get_fill_color=[255, 0, 0, 70],
            pickable=False,
        )
    )

# center map
all_points = pd.concat([live_points, anom_points], ignore_index=True)

if len(all_points) > 0:
    center_lat = float(all_points["latitude"].mean())
    center_lon = float(all_points["longitude"].mean())

    deck = pdk.Deck(
        map_provider="carto",
        map_style="dark",
        initial_view_state=pdk.ViewState(
            latitude=center_lat,
            longitude=center_lon,
            zoom=6,
            pitch=0,
        ),
        layers=layers,
        tooltip={
            "html": """
            <b>ICAO:</b> {icao}<br/>
            <b>Callsign:</b> {callsign}<br/>
            <b>Altitude:</b> {altitude}<br/>
            <b>Speed:</b> {speed}<br/>
            <b>Heading:</b> {heading}
            """
        },
    )

    st.pydeck_chart(deck, use_container_width=True)
else:
    st.warning("No map data available.")

# -----------------------------
# Alert
# -----------------------------
if len(anom_df) > 0:
    st.error("Anomaly detected!")
    try:
        if "alert_played" not in st.session_state:
            st.session_state.alert_played = True
            import winsound
            winsound.Beep(1500, 800)
    except Exception:
        pass
else:
    if "alert_played" in st.session_state:
        del st.session_state["alert_played"]