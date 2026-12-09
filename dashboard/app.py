import os

import httpx
import pandas as pd
import plotly.express as px
import streamlit as st

API_URL = os.environ.get("MANSARDE_API_URL", "http://localhost:8000")
MAP_LIMIT = 5000

st.set_page_config(page_title="Mansarde: flat prices in Paris", page_icon="🏠", layout="wide")


# ---------- Data ----------
@st.cache_data
def load_sales():
    sales = pd.read_csv("data/paris_flats.csv", parse_dates=["date"])
    sales["year"] = sales["date"].dt.year
    sales["month"] = sales["date"].dt.strftime("%Y-%m")
    return sales


sales = load_sales()

st.title("Flat prices in Paris")
st.caption("Real sales of flats in Paris. Describe the flat on the left: every chart follows your filters.")


# ---------- Task 2: filters in the sidebar ----------
st.sidebar.header("Your flat")
# Arrondissements: a list where the seller can pick several of the numbers 1 to 20, showing "All Paris" when empty
arrondissements = st.sidebar.multiselect("Arrondissements", range(1, 21), placeholder="All Paris")
# Surface (m²): a range from 9 to 300, with the whole range selected at the start
surface = st.sidebar.slider("Surface (m²)", 9, 300, (9, 300))
# Rooms: a range from 1 to 10, with the whole range selected at the start
rooms = st.sidebar.slider("Rooms", 1, 10, (1, 10))
# Year of the sale: one choice among "2024 and 2025", "2024" and "2025"
year = st.sidebar.radio("Year of the sale", ["2024 and 2025", "2024", "2025"])
st.sidebar.caption("Source: DVF sales of flats in Paris, 2024 and 2025 (Etalab, Licence Ouverte 2.0).")


def filter_sales(sales, arrondissements, surface, rooms):
    selected = sales[sales["surface_m2"].between(surface[0], surface[1])]
    # Keep the flats whose number of rooms is between rooms[0] and rooms[1]
    selected = selected[selected["rooms"].between(rooms[0], rooms[1])]
    if len(arrondissements) > 0:
        # Keep the flats whose arrondissement is in the list arrondissements
        selected = selected[selected["arrondissement"].isin(arrondissements)]
    return selected


def keep_year(sales, year):
    if year == "2024 and 2025":
        return sales
    return sales[sales["year"] == int(year)]


# flats ignores the year: the monthly trend shows 2024 and 2025
flats = filter_sales(sales, arrondissements, surface, rooms)
selected = keep_year(flats, year)
paris = keep_year(sales, year)

if len(selected) == 0:
    st.warning("No sale matches your filters. Widen the surface or the rooms.")
    st.stop()


# ---------- Task 3: KPIs ----------
median_m2 = selected["price_m2"].median()
median_price = selected["price_eur"].median()
median_surface = selected["surface_m2"].median()
paris_m2 = paris["price_m2"].median()
paris_price = paris["price_eur"].median()
paris_surface = paris["surface_m2"].median()
gap_m2 = (median_m2 - paris_m2) / paris_m2
gap_price = (median_price - paris_price) / paris_price
gap_surface = median_surface - paris_surface

col1, col2, col3, col4 = st.columns(4)
col1.metric("Sales", f"{len(selected):,}", border=True)
col2.metric("Median price per m²", f"{median_m2:,.0f} €", delta=f"{gap_m2:+.1%}", delta_description="vs Paris", delta_color="off", border=True)
col3.metric("Median price", f"{median_price:,.0f} €", delta=f"{gap_price:+.1%}", delta_description="vs Paris", delta_color="off", border=True)
col4.metric("Median surface", f"{median_surface:.0f} m²", delta=f"{gap_surface:+.0f} m²", delta_description="vs Paris", delta_color="off", border=True)


# ---------- Task 4: map of the sales ----------
left, right = st.columns([3, 2])

if len(selected) > MAP_LIMIT:
    map_sales = selected.sample(MAP_LIMIT, random_state=1)
else:
    map_sales = selected
map_center = {"lat": map_sales["latitude"].mean(), "lon": map_sales["longitude"].mean()}

with left:
    st.subheader("Where the flats sold")
    fig_map = px.scatter_map(
        map_sales,
        lat="latitude",
        lon="longitude",
        color="price_m2",
        hover_name="address",
        hover_data={"price_eur": ":,", "surface_m2": True, "latitude": False, "longitude": False},
        color_continuous_scale=["#D7CDFF", "#7214FF", "#2E0066"],
        range_color=[6000, 18000],
        labels={"price_m2": "€ per m²", "price_eur": "Price (€)", "surface_m2": "Surface (m²)"},
        map_style="carto-positron",
        center=map_center,
        zoom=11,
        height=460,
    )
    fig_map.update_layout(margin={"l": 0, "r": 0, "t": 0, "b": 0})
    st.plotly_chart(fig_map)
    st.caption(f"{len(map_sales):,} sales on the map, out of {len(selected):,}. Color: price per m².")


# ---------- Task 5: monthly trend ----------
monthly = flats.groupby("month", as_index=False).agg(
    median_price_m2=("price_m2", "median"),
    sales=("sale_id", "count"),
)
monthly = monthly[monthly["sales"] >= 10]

with right:
    st.subheader("Price per m², month by month")
    fig_trend = px.line(
        monthly,
        x="month",
        y="median_price_m2",
        markers=True,
        hover_data={"sales": True},
        labels={"month": "Month", "median_price_m2": "Median price per m² (€)", "sales": "Sales"},
        height=460,
    )
    fig_trend.update_traces(line_color="#7214FF")
    fig_trend.update_yaxes(tickformat=",")
    st.plotly_chart(fig_trend)
    st.caption("2024 and 2025, whatever the year filter. Months with fewer than 10 sales are hidden.")


# ---------- Task 6: comparable sales ----------
st.subheader("Comparable sales")
comparables = selected.sort_values("date", ascending=False)
st.dataframe(
    comparables,
    column_order=["date", "arrondissement", "address", "surface_m2", "rooms", "price_eur", "price_m2"],
    column_config={
        "date": st.column_config.DateColumn("Date", format="DD/MM/YYYY"),
        "arrondissement": st.column_config.NumberColumn("Arr."),
        "address": "Address",
        "surface_m2": st.column_config.NumberColumn("Surface (m²)"),
        "rooms": "Rooms",
        "price_eur": st.column_config.NumberColumn("Price (€)", format="localized"),
        "price_m2": st.column_config.NumberColumn("€ per m²", format="localized"),
    },
    hide_index=True,
    height=320,
)
st.caption(f"{len(comparables):,} sales, the most recent first.")


# ---------- Task 7: estimate my flat ----------
@st.cache_resource
def get_client():
    return httpx.Client(base_url=API_URL, timeout=60)


def ask_estimate(arrondissement, surface_m2, rooms):
    client = get_client()
    # The body of the request: a dictionary with the keys "arrondissement", "surface_m2" and "rooms"
    payload = {"arrondissement": arrondissement, "surface_m2": surface_m2, "rooms": rooms}
    # Send payload as JSON to the path /estimate of the API, in a POST request
    response = client.post("/estimate", json=payload)
    response.raise_for_status()
    return response.json()


st.subheader("Estimate my flat")
form_column, result_column = st.columns(2)

with form_column:
    with st.form("estimate"):
        arrondissement = st.selectbox("Arrondissement", range(1, 21), index=10)
        surface_m2 = st.number_input("Surface (m²)", min_value=9, max_value=300, value=45)
        flat_rooms = st.number_input("Rooms", min_value=1, max_value=10, value=2)
        submitted = st.form_submit_button("Estimate my flat", type="primary")

with result_column:
    if submitted:
        try:
            with st.spinner("Mansarde computes your estimate..."):
                estimate = ask_estimate(arrondissement, surface_m2, flat_rooms)
        except httpx.HTTPError as error:
            st.error(f"The Mansarde API at {API_URL} did not answer. Check that it runs, then try again.")
            st.caption(f"Details: {error}")
            st.stop()

        price_column, m2_column = st.columns(2)
        price_column.metric("Estimated price", f"{estimate['price_eur']:,} €", border=True)
        m2_column.metric("Price per m²", f"{estimate['price_m2']:,} €", border=True)
        st.caption("The estimate is off by about 20% on average: read it as an order of magnitude.")

        same_place = sales[sales["arrondissement"] == arrondissement]
        same_rooms = same_place[same_place["rooms"] == flat_rooms]
        close = same_rooms[same_rooms["surface_m2"].between(surface_m2 - 5, surface_m2 + 5)]
        if len(close) > 0:
            close_median = close["price_m2"].median()
            st.write(
                f"To compare: in arrondissement {arrondissement}, {len(close)} flats with {flat_rooms} rooms "
                f"and {surface_m2 - 5} to {surface_m2 + 5} m² sold in 2024 and 2025, "
                f"at a median of {close_median:,.0f} € per m²."
            )
    else:
        st.info("Describe the flat, then click **Estimate my flat**. The estimate comes from the Mansarde API.")
