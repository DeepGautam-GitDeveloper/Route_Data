
import streamlit as st
import folium
from folium.plugins import MeasureControl
from folium import FeatureGroup
from streamlit_folium import folium_static

import pandas as pd
import numpy as np
import requests
import requests_cache
import openmeteo_requests

from retry_requests import retry
from scipy import interpolate
from PIL import Image
from io import BytesIO
from datetime import datetime, timedelta
from pathlib import Path

from app import get_route

st.set_page_config(
    initial_sidebar_state="collapsed",
    layout="wide",
    page_title="Route Planner"
)

BASE_DIR = Path(__file__).resolve().parents[1]

hide_st_style = """
<style>
#MainMenu {visibility:hidden;}
footer {visibility:hidden;}
header {visibility:hidden;}
.block-container {padding:20px;}
.st-emotion-cache-aw8l5d {visibility:hidden;}
</style>
"""

st.markdown(hide_st_style, unsafe_allow_html=True)


# =====================================
# WEATHER DATA
# =====================================

@st.cache_data(ttl=1800)
def get_ecmwf_data(lat, lon):

    cache_session = requests_cache.CachedSession(
        str(BASE_DIR / ".cache"),
        expire_after=3600
    )

    retry_session = retry(
        cache_session,
        retries=5,
        backoff_factor=0.2
    )

    openmeteo = openmeteo_requests.Client(
        session=retry_session
    )

    url = "https://api.open-meteo.com/v1/ecmwf"

    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": [
            "temperature_2m",
            "relative_humidity_2m",
            "dew_point_2m",
            "precipitation",
            "weather_code",
            "surface_pressure",
            "cloud_cover",
            "cloud_cover_low",
            "cloud_cover_mid",
            "cloud_cover_high",
            "wind_speed_10m",
            "wind_direction_10m",
            "wind_gusts_10m",
            "surface_temperature",
            "temperature_1000hPa",
            "temperature_925hPa",
            "temperature_850hPa",
            "temperature_700hPa",
            "temperature_500hPa",
            "temperature_300hPa",
            "temperature_250hPa",
            "temperature_200hPa",
            "relative_humidity_1000hPa",
            "relative_humidity_925hPa",
            "relative_humidity_850hPa",
            "relative_humidity_700hPa",
            "relative_humidity_500hPa",
            "relative_humidity_300hPa",
            "relative_humidity_250hPa",
            "relative_humidity_200hPa",
            "windspeed_1000hPa",
            "windspeed_925hPa",
            "windspeed_850hPa",
            "windspeed_700hPa",
            "windspeed_500hPa",
            "windspeed_300hPa",
            "windspeed_250hPa",
            "windspeed_200hPa",
            "winddirection_1000hPa",
            "winddirection_925hPa",
            "winddirection_850hPa",
            "winddirection_700hPa",
            "winddirection_500hPa",
            "winddirection_300hPa",
            "winddirection_250hPa",
            "winddirection_200hPa"
        ],
        "wind_speed_unit": "kn",
        "timezone": "Asia/Kolkata"
    }

    responses = openmeteo.weather_api(url, params=params)

    hourly = responses[0].Hourly()

    data = {
        "Date_IST": pd.date_range(
            start=pd.to_datetime(hourly.Time(), unit="s"),
            periods=hourly.Variables(0).ValuesAsNumpy().size,
            freq=pd.Timedelta(seconds=hourly.Interval())
        )
    }

    variables = [
        "temperature_2m",
        "relative_humidity_2m",
        "dew_point_2m",
        "precipitation",
        "weather_code",
        "surface_pressure",
        "cloud_cover",
        "cloud_cover_low",
        "cloud_cover_mid",
        "cloud_cover_high",
        "wind_speed_10m",
        "wind_direction_10m",
        "wind_gusts_10m",
        "surface_temperature",
        "temperature_1000hPa",
        "temperature_925hPa",
        "temperature_850hPa",
        "temperature_700hPa",
        "temperature_500hPa",
        "temperature_300hPa",
        "temperature_250hPa",
        "temperature_200hPa",
        "relative_humidity_1000hPa",
        "relative_humidity_925hPa",
        "relative_humidity_850hPa",
        "relative_humidity_700hPa",
        "relative_humidity_500hPa",
        "relative_humidity_300hPa",
        "relative_humidity_250hPa",
        "relative_humidity_200hPa",
        "windspeed_1000hPa",
        "windspeed_925hPa",
        "windspeed_850hPa",
        "windspeed_700hPa",
        "windspeed_500hPa",
        "windspeed_300hPa",
        "windspeed_250hPa",
        "windspeed_200hPa",
        "winddirection_1000hPa",
        "winddirection_925hPa",
        "winddirection_850hPa",
        "winddirection_700hPa",
        "winddirection_500hPa",
        "winddirection_300hPa",
        "winddirection_250hPa",
        "winddirection_200hPa"
    ]

    for i, variable in enumerate(variables):
        data[variable] = hourly.Variables(i).ValuesAsNumpy()

    df = pd.DataFrame(data)

    df["Day"] = df["Date_IST"].dt.day
    df["Month"] = df["Date_IST"].dt.month
    df["Year"] = df["Date_IST"].dt.year
    df["Hour"] = df["Date_IST"].dt.hour

    return df


# =====================================
# DATA PARSING
# =====================================

def parsednt(df, date, time):

    day, month, year = map(int, date.split("-"))
    hour = int(time.split(":")[0])

    result = df[
        (df["Day"] == day) &
        (df["Month"] == month) &
        (df["Year"] == year) &
        (df["Hour"] == hour)
    ]

    if result.empty:
        raise ValueError(
            f"No weather data found for {date} {time}"
        )

    return result, result["surface_pressure"].iloc[0]


# =====================================
# INTERPOLATION
# =====================================

def interp_for_levels(
    ht,
    vals,
    new_ht,
    is_wind_dir=False,
    round_to=5
):

    if is_wind_dir:

        wrapped = np.unwrap(vals, period=360)

        f = interpolate.interp1d(
            ht,
            wrapped,
            kind="slinear"
        )

        result = f(new_ht) % 360

        return [
            10 * round(int(v) / 10)
            for v in result
        ]

    f = interpolate.interp1d(
        ht,
        vals,
        kind="slinear"
    )

    result = f(new_ht)

    return [
        round_to * round(int(v) / round_to)
        for v in result
    ]


def prepdata(filter_df, new_ht):

    old_ht = [
        500, 2500, 5000, 10000,
        18000, 30000, 35000, 40000
    ]

    wind_dir = []
    wind_speed = []
    temperature = []

    for level in [
        "200hPa", "250hPa", "300hPa", "500hPa",
        "700hPa", "850hPa", "925hPa", "1000hPa"
    ][::-1]:

        wind_dir.append(
            filter_df[f"winddirection_{level}"].iloc[0]
        )

        wind_speed.append(
            filter_df[f"windspeed_{level}"].iloc[0]
        )

        temperature.append(
            filter_df[f"temperature_{level}"].iloc[0]
        )

    new_wind_dir = interp_for_levels(
        old_ht, wind_dir, new_ht,
        is_wind_dir=True
    )[::-1]

    new_wind_speed = interp_for_levels(
        old_ht, wind_speed, new_ht
    )[::-1]

    new_temp = interp_for_levels(
        old_ht, temperature, new_ht,
        round_to=1
    )[::-1]

    return [
        f"{d % 360:03d}/{s:02d}({t:02d})"
        for d, s, t in zip(
            new_wind_dir,
            new_wind_speed,
            new_temp
        )
    ]


# =====================================
# SATELLITE IMAGERY
# =====================================

def get_satellite_image(url, filename):

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    image = Image.open(
        BytesIO(response.content)
    ).convert("RGB")

    cropped = image.crop(
        (103, 221, 1206, 1024)
    )

    output_path = BASE_DIR / filename

    cropped.save(output_path)

    return str(output_path)


# =====================================
# LIGHTNING DATA
# =====================================

def get_lightning_data():

    url = "https://ildn.in/imap-data.php"

    response = requests.get(
        url,
        params={"ut": "latest", "span": 30},
        timeout=30
    )

    response.raise_for_status()

    raw = response.content

    floats = np.frombuffer(
        raw[:len(raw) // 4 * 4],
        dtype=np.float32
    )

    doubles = np.frombuffer(
        raw[:len(raw) // 8 * 8],
        dtype=np.float64
    )

    N = len(floats) // 8

    result = []

    for i in range(N):

        timestamp = doubles[i * 4]

        lat = floats[i * 8 + 2]
        lon = floats[i * 8 + 3]
        age = floats[i * 8 + 4]

        if not np.isfinite([lat, lon, age, timestamp]).all():
            continue

        if age < 1800:

            if age <= 600:
                color = "red"
            elif age < 1200:
                color = "yellow"
            else:
                color = "green"

            result.append([
                datetime.fromtimestamp(timestamp).strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                float(lat),
                float(lon),
                color
            ])

    return result


# =====================================
# REPORT PAGE
# =====================================

if "route_name" not in st.query_params:

    st.error("No Route Defined!")
    st.stop()

route_name = st.query_params["route_name"]

st.subheader(route_name)

route_df = get_route(route_name)

if route_df is None:

    st.error("Route not found!")
    st.stop()

required = [
    "Point Name",
    "Latitude",
    "Longitude",
    "Date",
    "Time(IST)"
]

if not all(c in route_df.columns for c in required):

    st.error("Route CSV has missing columns.")
    st.stop()

route_df = route_df.copy()

route_df["Latitude"] = pd.to_numeric(
    route_df["Latitude"], errors="coerce"
)

route_df["Longitude"] = pd.to_numeric(
    route_df["Longitude"], errors="coerce"
)

if route_df[["Latitude", "Longitude"]].isna().any().any():

    st.error("Invalid coordinates in route.")
    st.stop()

levels = st.multiselect(
    "Levels to get data (ft):",
    np.arange(1000, 40000, 500),
    [
        1000, 2000, 3000, 5000, 7000,
        9000, 15000, 18000, 25000, 30000
    ]
)

if not levels:

    st.warning("Please select atmospheric levels.")
    st.stop()

finaldf = pd.DataFrame()
pressuredf = pd.DataFrame()

finaldf["Levels(ft)"] = levels[::-1]
pressuredf["Levels(ft)"] = ["Min QNH"]

points_list = []

try:

    progress = st.progress(0)

    for i, row in route_df.iterrows():

        pt_name = row["Point Name"]
        lat = row["Latitude"]
        lon = row["Longitude"]

        points_list.append([lat, lon])

        weather_df = get_ecmwf_data(lat, lon)

        minidf, qnh = parsednt(
            weather_df,
            str(row["Date"]),
            str(row["Time(IST)"])
        )

        key = (
            f"{pt_name} "
            f"({row['Date']} {row['Time(IST)']})"
        )

        finaldf[key] = prepdata(minidf, levels)
        pressuredf[key] = [int(qnh)]

        progress.progress(
            int((i + 1) / len(route_df) * 100)
        )

    progress.empty()

    st.dataframe(
        finaldf,
        use_container_width=True
    )

    st.dataframe(
        pressuredf,
        use_container_width=True
    )

except Exception as e:

    st.error(f"Weather data error: {e}")
    st.stop()


# =====================================
# SATELLITE AND LIGHTNING MAP
# =====================================

st.info(
    "Please wait for Satellite Imagery "
    "and Lightning Strikes Imagery..."
)

try:

    ir_image = get_satellite_image(
        "https://mausam.imd.gov.in/Satellite/3Dasiasec_ir1.jpg",
        "ir.jpg"
    )

    vis_image = get_satellite_image(
        "https://mausam.imd.gov.in/Satellite/3Dasiasec_vis.jpg",
        "vis.jpg"
    )

    all_data = get_lightning_data()

    map_ = folium.Map(
        location=[20, 80],
        zoom_start=4.5
    )

    folium.raster_layers.ImageOverlay(
        image=ir_image,
        bounds=[[40, 50], [0, 110]],
        pixelated=True,
        name="IR",
        opacity=1.0
    ).add_to(map_)

    folium.raster_layers.ImageOverlay(
        image=vis_image,
        bounds=[[40, 50], [0, 110]],
        pixelated=True,
        name="Visible",
        opacity=1.0,
        show=False
    ).add_to(map_)

    lt_layer = FeatureGroup(
        name="Lightning Strikes"
    )

    for d in all_data:

        folium.Marker(
            location=[d[1], d[2]],
            tooltip=d[0],
            icon=folium.DivIcon(
                html=(
                    f'<div style="background-color:{d[3]};'
                    'border-radius:50%;'
                    'width:5px;height:5px;"></div>'
                )
            )
        ).add_to(lt_layer)

    lt_layer.add_to(map_)

    route_layer = FeatureGroup(
        name="Route"
    )

    folium.PolyLine(
        locations=points_list,
        color="yellow",
        weight=5,
        opacity=0.8
    ).add_to(route_layer)

    pt_side1 = [
        [lat, lon - 1]
        for lat, lon in points_list
    ]

    pt_side2 = [
        [lat, lon + 1]
        for lat, lon in points_list
    ]

    folium.PolyLine(
        locations=pt_side1,
        color="blue",
        weight=2.5
    ).add_to(route_layer)

    folium.PolyLine(
        locations=pt_side2,
        color="blue",
        weight=2.5
    ).add_to(route_layer)

    route_layer.add_to(map_)

    folium.TileLayer(
        tiles="http://mt0.google.com/vt/lyrs=y&hl=en&x={x}&y={y}&z={z}",
        name="Google Hybrid",
        attr="Google"
    ).add_to(map_)

    folium.LayerControl().add_to(map_)
    map_.add_child(MeasureControl())

    st.subheader(
        "Satellite Imagery & Lightning Strikes"
    )

    folium_static(
        map_,
        width=1000,
        height=700
    )

    html_report = map_.get_root().render()

    st.download_button(
        label="Download HTML report",
        data=html_report,
        file_name="sat_lt.html",
        mime="text/html"
    )

except Exception as e:

    st.error(f"Satellite/Lightning error: {e}")
