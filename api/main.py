from contextlib import asynccontextmanager
from typing import Annotated

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Path, Query
from pydantic import BaseModel, Field

# The 52,552 flat sales of Paris in 2024 and 2025 (DVF)
sales = pd.read_csv("data/paris_flats.csv")

# The price model, loaded once when the API starts
models = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the file model/price_model.joblib into the dictionary models, under the key "price"
    models["price"] = joblib.load("model/price_model.joblib")
    yield
    # Empty the dictionary models
    models.clear()


DESCRIPTION = """
The Mansarde API serves the real flat sales of Paris in 2024 and 2025
(52,552 sales from DVF, the public register of property sales),
and estimates the price of a flat.

* **Arrondissements**: the number of sales and the median price per m2 of each arrondissement.
* **Sales**: the most recent sales, with filters, and the details of one sale.
* **Estimate**: the price of a flat, from its arrondissement, its surface and its rooms.

The estimate is off by about 20% on average: show it as an order of magnitude, not as an exact price.
"""

TAGS = [
    {"name": "Arrondissements", "description": "Key figures of the 20 arrondissements of Paris."},
    {"name": "Sales", "description": "The real flat sales of 2024 and 2025."},
    {"name": "Estimate", "description": "The price estimate of a flat, by a machine learning model."},
]

app = FastAPI(
    title="Mansarde API",
    description=DESCRIPTION,
    version="1.0.0",
    openapi_tags=TAGS,
    lifespan=lifespan,
)


@app.get("/", summary="Welcome message")
def welcome():
    """
    Check that the API runs, and count the sales it serves.
    """
    return {"message": "Welcome to the Mansarde API", "sales": len(sales)}


class ArrondissementSummary(BaseModel):
    arrondissement: int
    sales: int
    median_price_m2: int


@app.get(
    "/arrondissements",
    tags=["Arrondissements"],
    summary="List the 20 arrondissements",
    response_model=list[ArrondissementSummary],
)
def list_arrondissements():
    """
    One row per arrondissement, from the 1st to the 20th: the number of sales
    in 2024 and 2025, and the median price per m2 in euros.
    """
    # Group the sales by arrondissement
    groups = sales.groupby("arrondissement")
    # For each group, count the sale_id as sales, and take the median of price_m2 as median_price_m2
    summary = groups.agg(sales=("sale_id", "count"), median_price_m2=("price_m2", "median"))
    summary["median_price_m2"] = summary["median_price_m2"].round().astype(int)
    summary = summary.reset_index()
    return summary.to_dict(orient="records")


class ArrondissementDetail(BaseModel):
    arrondissement: int
    sales: int
    median_price_m2: int
    median_surface_m2: int


@app.get(
    "/arrondissements/{number}",
    tags=["Arrondissements"],
    summary="Get one arrondissement",
    response_model=ArrondissementDetail,
)
def get_arrondissement(
    # number comes from the path: a whole number from 1 to 20, described as "The number of the arrondissement, from 1 to 20"
    number: Annotated[int, Path(ge=1, le=20, description="The number of the arrondissement, from 1 to 20")],
):
    """
    The number of sales, the median price per m2 and the median surface
    of one arrondissement. A number outside 1 to 20 returns an error 422.
    """
    flats = sales[sales["arrondissement"] == number]
    # The median of the column price_m2 of flats
    median_price = flats["price_m2"].median()
    # The median of the column surface_m2 of flats
    median_surface = flats["surface_m2"].median()
    return {
        "arrondissement": number,
        "sales": len(flats),
        "median_price_m2": round(median_price),
        "median_surface_m2": round(median_surface),
    }


class Sale(BaseModel):
    sale_id: str
    date: str
    arrondissement: int
    postal_code: int
    address: str
    surface_m2: int
    rooms: int
    price_eur: int
    longitude: float
    latitude: float
    price_m2: int


@app.get(
    "/sales",
    tags=["Sales"],
    summary="Search the sales",
    response_model=list[Sale],
)
def search_sales(
    arrondissement: Annotated[int | None, Query(ge=1, le=20, description="Keep the sales of this arrondissement only")] = None,
    min_surface: Annotated[int | None, Query(ge=9, le=300, description="Keep the flats of this surface or more, in m2")] = None,
    max_price: Annotated[int | None, Query(gt=0, description="Keep the sales at this price or less, in euros")] = None,
    limit: Annotated[int, Query(ge=1, le=100, description="The number of sales to return, from 1 to 100")] = 10,
):
    """
    The most recent sales first. Every filter is optional: without any filter,
    you get the 10 most recent sales of Paris.
    """
    found = sales
    if arrondissement is not None:
        found = found[found["arrondissement"] == arrondissement]
    if min_surface is not None:
        found = found[found["surface_m2"] >= min_surface]
    if max_price is not None:
        found = found[found["price_eur"] <= max_price]
    found = found.sort_values(["date", "sale_id"], ascending=False)
    found = found.head(limit)
    return found.to_dict(orient="records")


@app.get(
    "/sales/{sale_id}",
    tags=["Sales"],
    summary="Get one sale",
    response_model=Sale,
)
def get_sale(
    sale_id: Annotated[str, Path(description="The id of the sale, as GET /sales returns it, such as 2025-1313997")],
):
    """
    The details of one sale. An unknown id returns an error 404.
    """
    found = sales[sales["sale_id"] == sale_id]
    if len(found) == 0:
        raise HTTPException(status_code=404, detail=f"No sale with the id {sale_id}")
    records = found.to_dict(orient="records")
    return records[0]


class Flat(BaseModel):
    # arrondissement: a whole number from 1 to 20, described as "The arrondissement of the flat, from 1 to 20"
    arrondissement: int = Field(ge=1, le=20, description="The arrondissement of the flat, from 1 to 20")
    # surface_m2: a whole number from 9 to 300, described as "The surface of the flat, in m2"
    surface_m2: int = Field(ge=9, le=300, description="The surface of the flat, in m2")
    # rooms: a whole number from 1 to 10, described as "The number of main rooms"
    rooms: int = Field(ge=1, le=10, description="The number of main rooms")

    model_config = {
        "json_schema_extra": {
            "examples": [{"arrondissement": 11, "surface_m2": 45, "rooms": 2}]
        }
    }


class Estimate(BaseModel):
    arrondissement: int
    surface_m2: int
    rooms: int
    price_m2: int
    price_eur: int


@app.post(
    "/estimate",
    tags=["Estimate"],
    summary="Estimate the price of a flat",
    response_model=Estimate,
)
def estimate(flat: Flat):
    """
    The estimated price per m2 and the estimated price of a flat, in euros.
    The model learned from the 52,552 sales: on sales it never saw,
    it is off by about 20% on average.
    """
    # Turn the flat into a table of one row, with the columns arrondissement, surface_m2 and rooms
    features = pd.DataFrame([flat.model_dump()])
    # Ask the model of models["price"] to predict the price per m2 of this row
    prediction = models["price"].predict(features)
    price_m2 = round(prediction[0])
    return {
        "arrondissement": flat.arrondissement,
        "surface_m2": flat.surface_m2,
        "rooms": flat.rooms,
        "price_m2": price_m2,
        "price_eur": price_m2 * flat.surface_m2,
    }
