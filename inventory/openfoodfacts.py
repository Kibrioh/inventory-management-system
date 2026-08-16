"""Open Food Facts API adapter.

The rest of the application calls this module instead of reaching directly into
urllib so tests can replace the network boundary with mocked responses.
"""

from __future__ import annotations

import json
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


PRODUCT_BASE_URL = "https://world.openfoodfacts.org/api/v3/product"
SEARCH_URL = "https://world.openfoodfacts.org/cgi/search.pl"
USER_AGENT = "inventory-management-system/1.0 (student project)"

_FIELDS = ",".join(
    [
        "code",
        "product_name",
        "generic_name",
        "brands",
        "ingredients_text",
        "categories",
        "quantity",
        "image_front_url",
        "nutriscore_grade",
        "nutriments",
    ]
)

JsonClient = Callable[[str], dict[str, Any]]


class OpenFoodFactsError(Exception):
    """Raised when Open Food Facts cannot be reached or parsed."""


class ProductNotFoundError(OpenFoodFactsError):
    """Raised when Open Food Facts does not have a matching product."""


def lookup_product(
    barcode: str | None = None,
    name: str | None = None,
    client: JsonClient | None = None,
) -> dict[str, Any]:
    if barcode:
        return fetch_product_by_barcode(barcode, client=client)
    if name:
        return search_product_by_name(name, client=client)
    raise ValueError("Provide either a barcode or product name.")


def fetch_product_by_barcode(
    barcode: str,
    client: JsonClient | None = None,
) -> dict[str, Any]:
    code = str(barcode).strip()
    if not code:
        raise ValueError("barcode is required.")

    params = urlencode({"fields": _FIELDS, "product_type": "all"})
    url = f"{PRODUCT_BASE_URL}/{quote(code)}?{params}"
    raw = (client or _request_json)(url)

    if _response_is_missing_product(raw):
        raise ProductNotFoundError("Product was not found in Open Food Facts.")
    return normalize_product(raw)


def search_product_by_name(
    product_name: str,
    client: JsonClient | None = None,
) -> dict[str, Any]:
    name = str(product_name).strip()
    if not name:
        raise ValueError("product name is required.")

    params = urlencode(
        {
            "search_terms": name,
            "search_simple": 1,
            "action": "process",
            "json": 1,
            "page_size": 1,
            "fields": _FIELDS,
        }
    )
    raw = (client or _request_json)(f"{SEARCH_URL}?{params}")
    products = raw.get("products") or []
    if not products:
        raise ProductNotFoundError("Product was not found in Open Food Facts.")

    return normalize_product({"status": 1, "product": products[0]})


def normalize_product(raw: dict[str, Any]) -> dict[str, Any]:
    product = raw.get("product") or {}
    nutriments = product.get("nutriments") or {}
    selected_nutriments = {
        key: nutriments[key]
        for key in (
            "energy-kcal_100g",
            "fat_100g",
            "sugars_100g",
            "proteins_100g",
            "salt_100g",
        )
        if key in nutriments
    }

    return {
        "barcode": str(product.get("code") or raw.get("code") or "").strip(),
        "product_name": (
            product.get("product_name")
            or product.get("generic_name")
            or "Unknown product"
        ).strip(),
        "brands": str(product.get("brands") or "").strip(),
        "ingredients_text": str(product.get("ingredients_text") or "").strip(),
        "categories": str(product.get("categories") or "").strip(),
        "quantity": str(product.get("quantity") or "").strip(),
        "image_url": str(product.get("image_front_url") or "").strip(),
        "nutriscore_grade": str(product.get("nutriscore_grade") or "").strip(),
        "nutriments": selected_nutriments,
    }


def _response_is_missing_product(raw: dict[str, Any]) -> bool:
    status = raw.get("status")
    return status in {0, "failure", "not_found"} or not raw.get("product")


def _request_json(url: str, timeout: int = 8) -> dict[str, Any]:
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
    )

    try:
        with urlopen(request, timeout=timeout) as response:
            encoding = response.headers.get_content_charset() or "utf-8"
            return json.loads(response.read().decode(encoding))
    except HTTPError as exc:
        if exc.code == 404:
            raise ProductNotFoundError(
                "Product was not found in Open Food Facts."
            ) from exc
        raise OpenFoodFactsError(
            f"Open Food Facts returned HTTP {exc.code}."
        ) from exc
    except (TimeoutError, URLError, json.JSONDecodeError) as exc:
        raise OpenFoodFactsError("Open Food Facts request failed.") from exc
