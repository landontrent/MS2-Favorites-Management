# description: Favorites Management microservice (REST API, JSON over HTTP)
#
# Made by: Landon Trent
# Created on: 12/4/2026
#
#
import json
import os
import tempfile
import threading

from flask import Flask, jsonify, request

PORT = 5003
DEFAULT_DATA_FILE = os.path.join("data", "favorites.json")
MAX_USER_ID_LENGTH = 100


class BadRequest(Exception):
    pass


def error(message, code=400):
    return jsonify({"status": "error", "message": message}), code


def load_favorites(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def save_favorites(path, favorites):
    folder = os.path.dirname(path) or "."
    os.makedirs(folder, exist_ok=True)
    handle, temp_path = tempfile.mkstemp(dir=folder, suffix=".tmp")
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        json.dump(favorites, file, indent=2)
    os.replace(temp_path, path)


def read_body():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise BadRequest("Request body must be a JSON object")
    return body


def read_user_id(value):
    if not isinstance(value, str) or not value.strip():
        raise BadRequest("userId is required and must be text")
    if len(value) > MAX_USER_ID_LENGTH:
        raise BadRequest(f"userId must be {MAX_USER_ID_LENGTH} characters or fewer")
    return value.strip()


def read_item_id(value):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise BadRequest("The item id must be text or a whole number")
    return str(value)


def read_item(value):
    if not isinstance(value, dict) or "id" not in value:
        raise BadRequest("item is required and must be an object with an id")
    read_item_id(value["id"])
    return value


def summary(items, message=None):
    result = {"status": "success", "favorites": items, "total": len(items)}
    if message:
        result["message"] = message
    return result


def create_app(data_file=None):
    app = Flask(__name__)
    path = data_file or os.environ.get("FAVORITES_DATA", DEFAULT_DATA_FILE)
    lock = threading.Lock()

    @app.post("/favorites")
    def add_favorite():
        try:
            body = read_body()
            user = read_user_id(body.get("userId"))
            item = read_item(body.get("item"))
        except BadRequest as problem:
            return error(str(problem))
        with lock:
            data = load_favorites(path)
            items = data.get(user, [])
            if any(str(saved["id"]) == str(item["id"]) for saved in items):
                return jsonify(summary(items, "Item was already a favorite")), 200
            items.append(item)
            data[user] = items
            save_favorites(path, data)
        return jsonify(summary(items, "Favorite saved")), 201

    @app.get("/favorites/<user_id>")
    def list_favorites(user_id):
        try:
            user = read_user_id(user_id)
        except BadRequest as problem:
            return error(str(problem))
        with lock:
            items = load_favorites(path).get(user, [])
        return jsonify({"userId": user, **summary(items)})

    @app.delete("/favorites")
    def remove_favorite():
        try:
            body = read_body()
            user = read_user_id(body.get("userId"))
            item_id = read_item_id(body.get("itemId"))
        except BadRequest as problem:
            return error(str(problem))
        with lock:
            data = load_favorites(path)
            items = data.get(user, [])
            kept = [saved for saved in items if str(saved["id"]) != item_id]
            if len(kept) == len(items):
                return error("That item is not in the favorites list", 404)
            data[user] = kept
            save_favorites(path, data)
        return jsonify(summary(kept, "Favorite removed"))

    @app.errorhandler(404)
    def not_found(_):
        return error("Unknown endpoint. Use /favorites", 404)

    @app.errorhandler(405)
    def wrong_method(_):
        return error("Wrong HTTP method for this endpoint", 405)

    @app.errorhandler(500)
    def server_error(_):
        return error("Something went wrong on the server", 500)

    return app


def main() -> None:
    """Start the HTTP service"""
    create_app().run(port=PORT)


if __name__ == "__main__":
    main()
