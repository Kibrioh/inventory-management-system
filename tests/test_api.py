from unittest.mock import patch

from inventory import openfoodfacts


def test_get_inventory_returns_seed_items(client):
    response = client.get("/inventory")

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 3
    assert all("id" in item for item in body["data"])


def test_get_single_inventory_item(client):
    response = client.get("/inventory/1")

    assert response.status_code == 200
    assert response.get_json()["data"]["id"] == 1


def test_get_single_inventory_item_not_found(client):
    response = client.get("/inventory/999")

    assert response.status_code == 404
    assert "error" in response.get_json()


def test_post_inventory_adds_item_to_array(client):
    payload = {
        "product_name": "Organic Tomato Soup",
        "brands": "Field Day",
        "ingredients_text": "Tomatoes, water, cane sugar, sea salt.",
        "price": 3.75,
        "stock": 9,
    }

    response = client.post("/inventory", json=payload)

    assert response.status_code == 201
    item = response.get_json()["data"]
    assert item["id"] == 4
    assert item["product_name"] == "Organic Tomato Soup"

    follow_up = client.get("/inventory/4")
    assert follow_up.status_code == 200


def test_post_inventory_can_enrich_from_openfoodfacts(client):
    product = {
        "barcode": "1234567890123",
        "product_name": "Organic Almond Milk",
        "brands": "Silk",
        "ingredients_text": "Filtered water, almonds, cane sugar.",
        "categories": "Plant-based beverages",
        "quantity": "946 ml",
        "image_url": "",
        "nutriments": {"proteins_100g": 0.4},
    }

    with patch(
        "inventory.app.openfoodfacts.lookup_product",
        return_value=product,
    ) as lookup:
        response = client.post(
            "/inventory",
            json={
                "barcode": "1234567890123",
                "price": 4.25,
                "stock": 16,
                "lookup_external": True,
            },
        )

    assert response.status_code == 201
    lookup.assert_called_once_with(barcode="1234567890123", name=None)
    item = response.get_json()["data"]
    assert item["product_name"] == "Organic Almond Milk"
    assert item["price"] == 4.25
    assert item["stock"] == 16


def test_patch_inventory_updates_price_and_stock(client):
    response = client.patch("/inventory/1", json={"price": 7.5, "stock": 5})

    assert response.status_code == 200
    item = response.get_json()["data"]
    assert item["price"] == 7.5
    assert item["stock"] == 5


def test_patch_inventory_rejects_invalid_payload(client):
    response = client.patch("/inventory/1", json={"color": "blue"})

    assert response.status_code == 400
    assert "valid field" in response.get_json()["error"]


def test_delete_inventory_removes_item(client):
    response = client.delete("/inventory/1")

    assert response.status_code == 200
    assert response.get_json()["data"]["id"] == 1
    assert client.get("/inventory/1").status_code == 404


def test_openfoodfacts_lookup_endpoint_returns_product(client):
    product = {
        "barcode": "123",
        "product_name": "Apple Juice",
        "brands": "Example",
        "ingredients_text": "Apple juice.",
        "categories": "Beverages",
        "quantity": "1 L",
        "image_url": "",
        "nutriments": {},
    }

    with patch(
        "inventory.app.openfoodfacts.lookup_product",
        return_value=product,
    ) as lookup:
        response = client.get("/openfoodfacts?barcode=123")

    assert response.status_code == 200
    lookup.assert_called_once_with(barcode="123", name=None)
    assert response.get_json()["data"]["product_name"] == "Apple Juice"


def test_openfoodfacts_lookup_endpoint_handles_missing_product(client):
    with patch(
        "inventory.app.openfoodfacts.lookup_product",
        side_effect=openfoodfacts.ProductNotFoundError("Not found."),
    ):
        response = client.get("/openfoodfacts?name=missing")

    assert response.status_code == 404
    assert response.get_json()["error"] == "Not found."
