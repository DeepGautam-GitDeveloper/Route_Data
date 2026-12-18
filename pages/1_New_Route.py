
import streamlit as st
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium
import pandas as pd
from datetime import datetime

from app import add_route, route_exists

st.set_page_config(
    initial_sidebar_state="collapsed",
    layout="wide",
    page_title="Route Planner"
)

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

st.header("Route Plotter")
st.caption("Add line feature on the map to plot the route")

col1, col2 = st.columns(2)

attr = "Google Maps"

tiles = "http://mt0.google.com/vt/lyrs=y&hl=en&x={x}&y={y}&z={z}"

m = folium.Map(
    location=[24.57, 76.89],
    tiles=tiles,
    attr=attr,
    zoom_start=4
)

Draw(export=True).add_to(m)

with col1:

    output = st_folium(
        m,
        width=700,
        height=500,
        key="new_route_map"
    )

col2.subheader("Route Information")

drawing = output.get("last_active_drawing") if output else None

if drawing:

    coordinates = drawing["geometry"].get("coordinates", [])

    if coordinates:

        lat_list = [c[1] for c in coordinates]
        lon_list = [c[0] for c in coordinates]

        today = datetime.now()

        routedf = pd.DataFrame({
            "Point Name": [
                f"Point {x}" for x in range(1, len(coordinates) + 1)
            ],
            "Latitude": lat_list,
            "Longitude": lon_list,
            "Date": [
                today.strftime("%d-%m-%Y")
            ] * len(coordinates),
            "Time(IST)": ["00:00"] * len(coordinates),
            "Remarks": ["Waypoint"] * len(coordinates)
        })

        route_name = col2.text_input("Route Name:")

        route_data_editor = col2.data_editor(
            routedf,
            num_rows="dynamic",
            use_container_width=True
        )

        if col2.button("Save Route Information"):

            if not route_name.strip():

                st.toast("❌ Route Name cannot be blank.")

            else:

                try:

                    with st.spinner("Saving route..."):

                        saved = add_route(
                            route_name,
                            route_data_editor
                        )

                    if saved:
                        st.success("✅ Route Saved Successfully!")
                    else:
                        st.error("❌ Route of same name already exists!")

                except Exception as e:

                    st.error(f"Unable to save route: {e}")

else:

    col2.info("No routes added.")
