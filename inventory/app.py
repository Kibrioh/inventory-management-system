"""Flask routes for the inventory management API and web UI."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request

from . import openfoodfacts, storage


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    base_dir = Path(__file__).resolve().parent.parent
    app = Flask(
        __name__,
        template_folder=str(base_dir / "templates"),
        static_folder=str(base_dir / "static"),
    )

    if test_config:
        app.config.update(test_config)

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/inventory")
    def get_inventory():
        items = storage.list_items()
        return jsonify({"count": len(items), "data": items})

    @app.get("/inventory/<int:item_id>")
    def get_inventory_item(item_id: int):
        item = storage.get_item(item_id)
        if item is None:
            return _error("Inventory item was not found.", 404)
        return jsonify({"data": item})

    @app.post("/inventory")
    def create_inventory_item():
        payload = _json_payload()
        if payload is None:
            return _error("Request body must be a JSON object.", 400)

        try:
            item_data = _maybe_enrich_from_openfoodfacts(payload)
            item = storage.add_item(item_data)
        except ValueError as exc:
            return _error(str(exc), 400)
        except openfoodfacts.ProductNotFoundError as exc:
            return _error(str(exc), 404)
        except openfoodfacts.OpenFoodFactsError as exc:
            return _error(str(exc), 502)

        response = jsonify({"data": item})
        response.status_code = 201
        return response

    @app.patch("/inventory/<int:item_id>")
    def update_inventory_item(item_id: int):
        payload = _json_payload()
        if payload is None:
            return _error("Request body must be a JSON object.", 400)

        try:
            item_data = _maybe_enrich_from_openfoodfacts(payload)
            item = storage.update_item(item_id, item_data)
        except ValueError as exc:
            return _error(str(exc), 400)
        except openfoodfacts.ProductNotFoundError as exc:
            return _error(str(exc), 404)
        except openfoodfacts.OpenFoodFactsError as exc:
            return _error(str(exc), 502)

        if item is None:
            return _error("Inventory item was not found.", 404)
        return jsonify({"data": item})

    @app.delete("/inventory/<int:item_id>")
    def delete_inventory_item(item_id: int):
        item = storage.delete_item(item_id)
        if item is None:
            return _error("Inventory item was not found.", 404)
        return jsonify({"data": item, "message": "Inventory item deleted."})

    @app.get("/openfoodfacts")
    def find_openfoodfacts_product():
        barcode = request.args.get("barcode", "").strip() or None
        name = request.args.get("name", "").strip() or None
        if not barcode and not name:
            return _error("Provide a barcode or name query parameter.", 400)

        try:
            product = openfoodfacts.lookup_product(barcode=barcode, name=name)
        except ValueError as exc:
            return _error(str(exc), 400)
        except openfoodfacts.ProductNotFoundError as exc:
            return _error(str(exc), 404)
        except openfoodfacts.OpenFoodFactsError as exc:
            return _error(str(exc), 502)

        return jsonify({"data": product})

    return app


def _json_payload() -> dict[str, Any] | None:
    payload = request.get_json(silent=True)
    return payload if isinstance(payload, dict) else None


def _maybe_enrich_from_openfoodfacts(payload: dict[str, Any]) -> dict[str, Any]:
    item_data = dict(payload)
    lookup_external = bool(
        item_data.pop("lookup_external", False) or item_data.pop("enrich", False)
    )
    if not lookup_external:
        return item_data

    barcode = item_data.get("barcode")
    name = item_data.get("product_name") or item_data.get("name")
    product = openfoodfacts.lookup_product(barcode=barcode, name=name)
    return {**product, **_without_empty_values(item_data)}


def _without_empty_values(data: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in data.items() if value not in (None, "")}


def _error(message: str, status_code: int):
    response = jsonify({"error": message})
    response.status_code = status_code
    return response
