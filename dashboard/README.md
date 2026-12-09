# Mansarde seller dashboard

Mansarde is a fictional Paris proptech; the sales are real: 52,552 flat sales in Paris in 2024 and 2025, from DVF (Etalab, Licence Ouverte 2.0).

The dashboard reads `data/paris_flats.csv` for the filters, the KPIs, the map, the monthly trend and the table. The form "Estimate my flat" calls the Mansarde API: `POST /estimate`.

## Files

| File | What it holds |
| --- | --- |
| `app.py` | The Streamlit dashboard |
| `data/paris_flats.csv` | The 52,552 sales |
| `requirements.txt` | The pinned libraries |
| `.streamlit/config.toml` | The colors of Mansarde |

## Setup

Run every command from this folder, with Python 3.13:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

1. Start the Mansarde API in another terminal, from the folder `api`: `uvicorn main:app --reload`. It listens on http://localhost:8000.
2. Start the dashboard:

```bash
streamlit run app.py
```

It opens http://localhost:8501. The first time, Streamlit asks for an email in the terminal: press Enter to skip.

The dashboard calls the API at the URL of the environment variable `MANSARDE_API_URL`, or `http://localhost:8000` when it is not set:

```bash
MANSARDE_API_URL=http://localhost:8000 streamlit run app.py
```

In a container, Streamlit listens on every address of the container, on port 8501: `streamlit run app.py --server.port 8501 --server.address 0.0.0.0`, with `MANSARDE_API_URL` set to the address of the API.

When the API does not answer, the form shows an error message and the rest of the dashboard keeps working. The request waits 60 seconds at most.

## Check

With the filters arrondissement 11, surface 35 to 55 m², rooms 2 to 2, year 2025: 440 sales, median price per m² 9,894 € (+1.4% vs Paris), median price 421,348 €, median surface 42 m². The estimate of a flat of 45 m² with 2 rooms in the 11th: 437,085 €, 9,713 € per m².
