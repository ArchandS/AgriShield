import requests
import pandas as pd

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ELEVATION_URL = "https://api.open-meteo.com/v1/elevation"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

HOURLY = [
    "temperature_2m", "dew_point_2m", "relative_humidity_2m",
    "wind_speed_10m", "cloud_cover", "precipitation",
    "precipitation_probability",
]

def get_elevation(lat, lon):
    r = requests.get(ELEVATION_URL, params={"latitude": lat, "longitude": lon}, timeout=20)
    r.raise_for_status()
    return r.json()["elevation"][0]

def get_forecast(lat, lon, days=2):
    params = {
        "latitude": lat, "longitude": lon,
        "hourly": ",".join(HOURLY),
        "forecast_days": days,
        "timezone": "Asia/Kolkata",
    }
    r = requests.get(FORECAST_URL, params=params, timeout=20)
    r.raise_for_status()
    data = r.json()
    df = pd.DataFrame(data["hourly"])
    df["time"] = pd.to_datetime(df["time"])
    df.attrs["grid_elevation"] = data.get("elevation")  # elevation of the weather grid cell
    return df

def get_history(lat, lon, start, end):
    # Archive has no precipitation_probability, so drop it
    hourly = [h for h in HOURLY if h != "precipitation_probability"]
    params = {
        "latitude": lat, "longitude": lon,
        "start_date": start, "end_date": end,
        "hourly": ",".join(hourly),
        "timezone": "Asia/Kolkata",
    }
    r = requests.get(ARCHIVE_URL, params=params, timeout=60)
    r.raise_for_status()
    df = pd.DataFrame(r.json()["hourly"])
    df["time"] = pd.to_datetime(df["time"])
    return df

if __name__ == "__main__":
    lat, lon = 11.41, 76.70  # Ooty

    elev = get_elevation(lat, lon)
    fc = get_forecast(lat, lon)
    print(f"Plot elevation: {elev} m | Weather grid elevation: {fc.attrs['grid_elevation']} m")

    night = fc[(fc.time.dt.hour >= 0) & (fc.time.dt.hour <= 6)]
    print("Coldest forecast hour (0-6 AM):")
    print(night.loc[night.temperature_2m.idxmin()])

    hist = get_history(lat, lon, "2025-12-01", "2026-02-28")
    hist.to_csv("data/history_ooty.csv", index=False)
    print(f"Saved {len(hist)} hourly history rows")