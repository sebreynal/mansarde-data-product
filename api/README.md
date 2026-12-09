# Mansarde API

The API of Mansarde, the Paris proptech of the exercises: the real flat sales of Paris in 2024 and 2025, and a price estimate by a scikit-learn model.

## Run it

From this folder, in a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open http://localhost:8000/docs. In a second terminal, with the API running: `python check_api.py`.

In a container, Uvicorn listens on every address of the container, on port 8000: `uvicorn main:app --host 0.0.0.0 --port 8000`.

## Endpoints

| Method | Path | What it returns |
| --- | --- | --- |
| GET | `/` | A welcome message and the number of sales |
| GET | `/arrondissements` | The 20 arrondissements: number of sales, median price per m2 |
| GET | `/arrondissements/{number}` | One arrondissement (1 to 20), with its median surface |
| GET | `/sales` | The most recent sales; filters `arrondissement`, `min_surface`, `max_price`, `limit` (10 by default, 100 at most) |
| GET | `/sales/{sale_id}` | One sale, or a 404 error |
| POST | `/estimate` | The estimated price per m2 and price of a flat, from `{"arrondissement": 11, "surface_m2": 45, "rooms": 2}` |

## Files

- `main.py`: the API
- `data/paris_flats.csv`: 52,552 flat sales in Paris, 2024 and 2025. Source: DVF géolocalisées (Etalab), Licence Ouverte 2.0. Kept: sales of exactly one flat, 9 to 300 m2, 1 to 10 rooms, 3,000 to 35,000 euros per m2.
- `model/train_model.py`: trains the model (`python model/train_model.py`, from this folder)
- `model/price_model.joblib`: the trained model (scikit-learn 1.9.1, 185 KB)
- `check_api.py`: sends the requests of the front-end and prints the status codes

The model learned from the arrondissement, the surface and the rooms. On the 10,511 sales it never saw, it is off by 1,851 euros per m2 on average, about 20% of the real price. Half of its estimates are within 14% of the real price.
