
import streamlit as st
import pandas as pd
import os
import re
from pathlib import Path
from urllib.parse import quote

# =========================================
# CONFIGURATION
# =========================================

st.set_page_config(
    initial_sidebar_state="collapsed",
    page_title="Route Planner"
)

BASE_DIR = Path(__file__).resolve().parent
ROUTES_DIR = BASE_DIR / "routes"

ROUTES_DIR.mkdir(parents=True, exist_ok=True)


# =========================================
# BACKEND FUNCTIONS
# =========================================

def normalize_route_name(name):

    if not isinstance(name, str) or not name.strip():
        raise ValueError("Route name cannot be blank.")

    name = re.sub(r"\s+", "_", name.strip())

    if not re.fullmatch(r"[\w-]+", name):
        raise ValueError("Invalid route name.")

    return name


def get_route_path(name):

    return ROUTES_DIR / f"{normalize_route_name(name)}.csv"


def get_all_routes():

    return sorted([
        file.stem
        for file in ROUTES_DIR.glob("*.csv")
        if file.is_file()
    ])


def route_exists(name):

    return get_route_path(name).is_file()


def add_route(name, df):

    path = get_route_path(name)

    if path.exists():
        return False

    if not isinstance(df, pd.DataFrame) or df.empty:
        raise ValueError("Route data is empty.")

    df.to_csv(path, index=False)

    return True


def get_route(name):

    path = get_route_path(name)

    if not path.is_file():
        return None

    return pd.read_csv(path)


def update_route(name, df):

    path = get_route_path(name)

    if not path.is_file():
        return False

    if not isinstance(df, pd.DataFrame) or df.empty:
        raise ValueError("Route data is empty.")

    df.to_csv(path, index=False)

    return True


def delete_route(name):

    path = get_route_path(name)

    if not path.is_file():
        return False

    path.unlink()

    return True


def generate_report(name):

    df = get_route(name)

    if df is None:
        return None

    return {
        "route_name": normalize_route_name(name),
        "total_points": len(df),
        "data": df
    }


def validate_coordinates(df):

    if not {"Latitude", "Longitude"}.issubset(df.columns):
        return False

    lat = pd.to_numeric(df["Latitude"], errors="coerce")
    lon = pd.to_numeric(df["Longitude"], errors="coerce")

    return (
        lat.notna().all()
        and lon.notna().all()
        and lat.between(-90, 90).all()
        and lon.between(-180, 180).all()
    )


# =========================================
# FRONTEND
# =========================================

hide_st_style = """
<style>
#MainMenu {visibility:hidden;}
footer {visibility:hidden;}
header {visibility:hidden;}
.block-container {padding:0px;}
.st-emotion-cache-aw8l5d {visibility:hidden;}

div[class="st-emotion-cache-1xw8zd0 e1f1d6gn0"] {
    border:2px solid #438DDC;
    display:flex;
}

#newtable {
    width:100%;
}

.first_header {
    width:80%;
}

.second_header, .third_header {
    width:10%;
    text-align:center;
}

th {
    background-color:#1d3e57;
}

a {
    text-decoration:none;
}
</style>
"""

st.markdown(hide_st_style, unsafe_allow_html=True)

st.header("Route Plotter")

with st.container(border=True):

    col1, col2, col3 = st.columns([4, 9, 3])

    col1.caption("Want to add a new route?")

    col3.page_link(
        "pages/1_New_Route.py",
        label="Add Route",
        icon="🛫"
    )

st.subheader("Available Routes")

routes_list = get_all_routes()

route_list_table = """
<table id="newtable">
<tr>
<th class="first_header">Route Name</th>
<th class="second_header">Edit/Delete</th>
<th class="third_header">Report</th>
</tr>
"""

for route in routes_list:

    encoded_name = quote(route, safe="")

    edit_url = f"/Edit_Route?route_name={encoded_name}"
    report_url = f"/Report?route_name={encoded_name}"

    route_list_table += f"""
    <tr>
        <td>{route}</td>
        <td style="text-align:center">
            <a href="{edit_url}">📝</a>
        </td>
        <td style="text-align:center">
            <a href="{report_url}">🌩</a>
        </td>
    </tr>
    """

route_list_table += "</table>"

st.markdown(route_list_table, unsafe_allow_html=True)

if not routes_list:
    st.info("No routes available. Please add a new route.")
