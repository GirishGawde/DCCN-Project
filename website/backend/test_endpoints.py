"""
Standalone script to start the Flask app and test both endpoints using
Flask's built-in test client. No network required.
"""
import sys
import json
import os

os.chdir(r"c:\Users\Girish Gawde\OneDrive\Desktop\sem5\lab\DCN\Project\Live_Bus\website\backend")

from app import create_app

app = create_app()

with app.test_client() as client:
    print("=" * 60)
    print("Testing GET /api/health")
    print("=" * 60)
    r = client.get("/api/health")
    print(f"Status: {r.status_code}")
    data = json.loads(r.data)
    print(json.dumps(data, indent=2))

    print()
    print("=" * 60)
    print("Testing GET /api/routes")
    print("=" * 60)
    r = client.get("/api/routes")
    print(f"Status: {r.status_code}")
    data = json.loads(r.data)
    print(json.dumps(data, indent=2))
