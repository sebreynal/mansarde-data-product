"""Train the price model of Mansarde and save it in model/price_model.joblib.

Run it from the root of the project:  python model/train_model.py
Features: arrondissement, surface_m2, rooms. Target: price_m2 (euros per m2).
"""
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

sales = pd.read_csv("data/paris_flats.csv")
features = sales[["arrondissement", "surface_m2", "rooms"]]
target = sales["price_m2"]

# Keep 20% of the sales aside: the model never sees them while it learns
X_train, X_test, y_train, y_test = train_test_split(features, target, test_size=0.2, random_state=42)

# The arrondissement is a category, not a quantity: one column of 0 and 1 per arrondissement
encoder = ColumnTransformer(
    [("arrondissement", OneHotEncoder(handle_unknown="ignore", sparse_output=False), ["arrondissement"])],
    remainder="passthrough",
)
model = make_pipeline(encoder, HistGradientBoostingRegressor(random_state=42))
model.fit(X_train, y_train)

# Measure the error on the sales the model never saw
predictions = model.predict(X_test)
error = mean_absolute_error(y_test, predictions)
gaps = (predictions - y_test).abs() / y_test
average_gap = gaps.mean() * 100
median_gap = gaps.median() * 100
share_within_20 = (gaps <= 0.2).mean() * 100
print(f"Test sales: {len(y_test)}")
print(f"Average error: {round(error)} euros per m2, or {round(average_gap)}% of the real price")
print(f"Half of the estimates are within {round(median_gap)}% of the real price")
print(f"Estimates within 20% of the real price: {round(share_within_20)}%")

# Learn again from all the sales, then save the model in one file
model.fit(features, target)
joblib.dump(model, "model/price_model.joblib")
print("Saved model/price_model.joblib")
