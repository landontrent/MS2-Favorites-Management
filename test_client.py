# description: small test program that calls the Favorites Management microservice
#
# Made by: Landon Trent
# Created on: 12/4/2026
#
# 1. In one terminal:   python app.py
# 2. In another:        python test_client.py
#

import json
import urllib.error
import urllib.request

BASE = "http://localhost:5003"


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as problem:
        return problem.code, json.load(problem)


DEMOS = [
    ("Story 1: save a favorite", "POST", "/favorites",
     {"userId": "demo-user", "item": {"id": "r1", "name": "Levi's 501 Original Jeans"}}),
    ("Story 1: save another", "POST", "/favorites",
     {"userId": "demo-user", "item": {"id": "r2", "name": "Adidas Track Pants"}}),
    ("Story 2: retrieve the favorites", "GET", "/favorites/demo-user", None),
    ("Remove a favorite", "DELETE", "/favorites", {"userId": "demo-user", "itemId": "r1"}),
    ("Retrieve again", "GET", "/favorites/demo-user", None),
    ("Error: item has no id", "POST", "/favorites", {"userId": "demo-user", "item": {"name": "oops"}}),
]

if __name__ == "__main__":
    for title, method, path, body in DEMOS:
        status, out = call(method, path, body)
        print(f"--- {title}  (HTTP {status})")
        print(json.dumps(out, indent=2))
    call("DELETE", "/favorites", {"userId": "demo-user", "itemId": "r2"})  # tidy up
