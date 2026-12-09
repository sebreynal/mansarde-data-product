import httpx

BASE_URL = "http://localhost:8000"

# The requests Hugo will send: the method, the path, and the JSON body (None for a GET)
checks = [
    ("GET", "/arrondissements", None),
    ("GET", "/arrondissements/11", None),
    ("GET", "/arrondissements/21", None),
    ("GET", "/sales?arrondissement=11&min_surface=40&max_price=400000&limit=3", None),
    ("GET", "/sales?limit=500", None),
    ("GET", "/sales/2025-1313997", None),
    ("GET", "/sales/2023-0000001", None),
    ("POST", "/estimate", {"arrondissement": 11, "surface_m2": 45, "rooms": 2}),
    ("POST", "/estimate", {"arrondissement": 11, "surface_m2": 2000, "rooms": 2}),
]

# Send each request, then print its status code, method and path, and the first 90 characters of the answer
for method, path, body in checks:
    response = httpx.request(method, BASE_URL + path, json=body)
    start = response.text[:90]
    print(response.status_code, method, path)
    print("   ", start)
