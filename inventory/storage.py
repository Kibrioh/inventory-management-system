"""In-memory inventory storage used to simulate a database table."""

from __future__ import annotations

from copy import deepcopy
from typing import Any


_INITIAL_INVENTORY: list[dict[str, Any]] = [
    {
        "id": 1,
        "barcode": "3017620422003",
        "product_name": "Hazelnut Cocoa Spread",
        "brands": "Ferrero",
        "ingredients_text": "Sugar, palm oil, hazelnuts, skimmed milk powder, cocoa.",
        "categories": "Spreads, Breakfasts, Sweet spreads",
        "quantity": "350 g",
        "price": 6.99,
        "stock": 18,
        "image_url": "",
        "nutriments": {
            "energy-kcal_100g": 539,
            "fat_100g": 30.9,
            "sugars_100g": 56.3,
            "proteins_100g": 6.3,
            "salt_100g": 0.107,
        },
    },
    {
        "id": 2,
        "barcode": "737628064502",
        "product_name": "Organic Almond Milk",
        "brands": "Silk",
        "ingredients_text": "Filtered water, almonds, cane sugar, sea salt.",
        "categories": "Plant-based foods, Plant-based beverages",
        "quantity": "946 ml",
        "price": 4.49,
        "stock": 24,
        "image_url": "",
        "nutriments": {
            "energy-kcal_100g": 25,
            "fat_100g": 1.1,
            "sugars_100g": 2.5,
            "proteins_100g": 0.4,
            "salt_100g": 0.13,
        },
    },
    {
        "id": 3,
        "barcode": "041196910045",
        "product_name": "Whole Grain Oat Cereal",
        "brands": "Nature's Path",
        "ingredients_text": "Whole grain oats, whole grain wheat, cane sugar, sea salt.",
        "categories": "Breakfast cereals, Cereals and potatoes",
        "quantity": "325 g",
        "price": 5.25,
        "stock": 12,
        "image_url": "",
        "nutriments": {
            "energy-kcal_100g": 370,
            "fat_100g": 4.4,
            "sugars_100g": 8.5,
            "proteins_100g": 10.0,
            "salt_100g": 0.58,
        },
    },
]

_inventory: list[dict[str, Any]] = deepcopy(_INITIAL_INVENTORY)
_next_id = max(item["id"] for item in _inventory) + 1

_ALLOWED_FIELDS = {
    "barcode",
    "product_name",
    "brands",
    "ingredients_text",
    "categories",
    "quantity",
    "price",
    "stock",
    "image_url",
    "nutriments",
}


def reset_inventory() -> list[dict[str, Any]]:
    """Reset the mock database to its original seed values."""

    global _inventory, _next_id
    _inventory = deepcopy(_INITIAL_INVENTORY)
    _next_id = max(item["id"] for item in _inventory) + 1
    return list_items()


def list_items() -> list[dict[str, Any]]:
    return deepcopy(_inventory)


def get_item(item_id: int) -> dict[str, Any] | None:
    for item in _inventory:
        if item["id"] == item_id:
            return deepcopy(item)
    return None


def add_item(data: dict[str, Any]) -> dict[str, Any]:
    global _next_id

    cleaned = _prepare_item_data(data, partial=False)
    item = {
        "id": _next_id,
        "barcode": "",
        "product_name": "",
        "brands": "",
        "ingredients_text": "",
        "categories": "",
        "quantity": "",
        "price": 0.0,
        "stock": 0,
        "image_url": "",
        "nutriments": {},
        **cleaned,
    }

    _inventory.append(item)
    _next_id += 1
    return deepcopy(item)


def update_item(item_id: int, changes: dict[str, Any]) -> dict[str, Any] | None:
    cleaned = _prepare_item_data(changes, partial=True)
    if not cleaned:
        raise ValueError("Provide at least one valid field to update.")

    for item in _inventory:
        if item["id"] == item_id:
            item.update(cleaned)
            return deepcopy(item)
    return None


def delete_item(item_id: int) -> dict[str, Any] | None:
    for index, item in enumerate(_inventory):
        if item["id"] == item_id:
            return deepcopy(_inventory.pop(index))
    return None


def _prepare_item_data(data: dict[str, Any], partial: bool) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object.")

    mapped = dict(data)
    if "brand" in mapped and "brands" not in mapped:
        mapped["brands"] = mapped["brand"]
    if "ingredients" in mapped and "ingredients_text" not in mapped:
        mapped["ingredients_text"] = mapped["ingredients"]

    cleaned: dict[str, Any] = {}
    for field in _ALLOWED_FIELDS:
        if field not in mapped:
            continue
        value = mapped[field]
        if value is None:
            continue
        if field == "price":
            cleaned[field] = _coerce_price(value)
        elif field == "stock":
            cleaned[field] = _coerce_stock(value)
        elif field == "nutriments":
            if not isinstance(value, dict):
                raise ValueError("nutriments must be an object.")
            cleaned[field] = deepcopy(value)
        else:
            cleaned[field] = str(value).strip()

    if not partial:
        missing = []
        if not cleaned.get("product_name"):
            missing.append("product_name")
        if "price" not in cleaned:
            missing.append("price")
        if "stock" not in cleaned:
            missing.append("stock")
        if missing:
            raise ValueError(f"Missing required field(s): {', '.join(missing)}.")

    return cleaned


def _coerce_price(value: Any) -> float:
    try:
        price = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("price must be a number.") from exc

    if price < 0:
        raise ValueError("price cannot be negative.")
    return round(price, 2)


def _coerce_stock(value: Any) -> int:
    if isinstance(value, float) and not value.is_integer():
        raise ValueError("stock must be a whole number.")

    try:
        stock = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("stock must be a whole number.") from exc

    if stock < 0:
        raise ValueError("stock cannot be negative.")
    return stock
