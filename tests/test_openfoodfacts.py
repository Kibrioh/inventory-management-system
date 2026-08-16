import pytest

from inventory.openfoodfacts import (
    ProductNotFoundError,
    fetch_product_by_barcode,
    search_product_by_name,
)


def test_fetch_product_by_barcode_uses_v3_endpoint_and_normalizes_product():
    seen_urls = []

    def fake_client(url):
        seen_urls.append(url)
        return {
            "status": "success",
            "product": {
                "code": "1234567890123",
                "product_name": "Organic Almond Milk",
                "brands": "Silk",
                "ingredients_text": "Filtered water, almonds.",
                "categories": "Plant-based beverages",
                "quantity": "946 ml",
                "nutriments": {
                    "energy-kcal_100g": 25,
                    "proteins_100g": 0.4,
                    "unneeded_value": "ignored",
                },
            },
        }

    product = fetch_product_by_barcode("1234567890123", client=fake_client)

    assert "/api/v3/product/1234567890123" in seen_urls[0]
    assert "fields=" in seen_urls[0]
    assert product["product_name"] == "Organic Almond Milk"
    assert product["nutriments"] == {
        "energy-kcal_100g": 25,
        "proteins_100g": 0.4,
    }


def test_fetch_product_by_barcode_raises_not_found_for_missing_product():
    def fake_client(_url):
        return {"status": 0}

    with pytest.raises(ProductNotFoundError):
        fetch_product_by_barcode("000", client=fake_client)


def test_search_product_by_name_uses_search_endpoint():
    seen_urls = []

    def fake_client(url):
        seen_urls.append(url)
        return {
            "products": [
                {
                    "code": "987",
                    "product_name": "Tomato Soup",
                    "brands": "Field Day",
                }
            ]
        }

    product = search_product_by_name("tomato soup", client=fake_client)

    assert "cgi/search.pl" in seen_urls[0]
    assert "search_terms=tomato+soup" in seen_urls[0]
    assert product["barcode"] == "987"
    assert product["product_name"] == "Tomato Soup"
