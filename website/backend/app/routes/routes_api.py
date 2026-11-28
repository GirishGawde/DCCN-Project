"""
app/routes/routes_api.py – GET /api/routes

Returns all routes with their stops and polyline points.

Response shape (from api.md):
[{
  "id": 1, "name": "Panjim to Goa University", "lengthKm": 6.0,
  "stops": [{ "id": 1, "name": "Panjim Bus Stand", "pos": 0.0 }],
  "points": [{ "lat": 15.4989, "lon": 73.8278 }]
}]

`pos` is the stop's position along the route from 0.0 to 1.0.
API uses camelCase; database uses snake_case – conversion happens here.
"""
from flask import Blueprint, jsonify

from app.db import query_all

bp = Blueprint("routes_api", __name__, url_prefix="/api")


@bp.get("/routes")
def list_routes():
    routes = query_all("SELECT id, name, length_km FROM routes ORDER BY id")

    result = []
    for route in routes:
        route_id = route["id"]

        # Fetch stops for this route, ordered by sequence
        stops_rows = query_all(
            "SELECT id, name, pos FROM stops WHERE route_id = ? ORDER BY seq",
            (route_id,),
        )
        stops = [
            {"id": s["id"], "name": s["name"], "pos": s["pos"]}
            for s in stops_rows
        ]

        # Fetch polyline points for this route, ordered by sequence
        points_rows = query_all(
            "SELECT lat, lon FROM route_points WHERE route_id = ? ORDER BY seq",
            (route_id,),
        )
        points = [{"lat": p["lat"], "lon": p["lon"]} for p in points_rows]

        result.append({
            "id": route_id,
            "name": route["name"],
            "lengthKm": route["length_km"],   # snake_case -> camelCase
            "stops": stops,
            "points": points,
        })

    return jsonify(result)
