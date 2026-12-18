
import streamlit as st

from app import get_route, update_route, delete_route

st.set_page_config(
    initial_sidebar_state="collapsed",
    page_title="Edit Route - Route Planner"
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

if "route_name" not in st.query_params:

    st.error("❌ No Routes Defined!")

    st.stop()

route_name = st.query_params["route_name"]

st.subheader(route_name)

try:

    route_df = get_route(route_name)

    if route_df is None:

        st.error("❌ Route not found.")
        st.stop()

    route_data_editor = st.data_editor(
        route_df,
        num_rows="dynamic",
        use_container_width=True,
        key="edit_route_data"
    )

    col1, col2 = st.columns(2)

    if col1.button("Update Route"):

        try:

            with st.spinner("Saving route..."):

                success = update_route(
                    route_name,
                    route_data_editor
                )

            if success:
                st.success("✅ Route Saved Successfully!")
                st.rerun()

        except Exception as e:

            st.error(f"Update failed: {e}")

    if col2.button("Delete Route"):

        st.session_state["confirm_delete"] = True

    if st.session_state.get("confirm_delete", False):

        st.warning("Are you sure you want to delete this route?")

        yes, no = st.columns(2)

        if yes.button("Confirm Delete"):

            if delete_route(route_name):

                st.success("✅ Route Deleted Successfully!")

                st.session_state["confirm_delete"] = False

                st.query_params.clear()

                st.switch_page("app.py")

        if no.button("Cancel"):

            st.session_state["confirm_delete"] = False
            st.rerun()

except Exception as e:

    st.error(f"Error: {e}")
  
