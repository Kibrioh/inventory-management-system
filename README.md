# Inventory Management System

A Flask inventory API with a browser interface, a CLI client, an in-memory mock database, and an Open Food Facts lookup adapter.

## Problem Definition

The app manages grocery inventory items stored in a temporary Python array. Each item has an `id`, product details that resemble Open Food Facts data, a `price`, and a `stock` level. User actions in the browser UI or CLI trigger Flask endpoints, and the endpoints update the array.

| Route | Inputs | Output | Data change | UI and CLI trigger |
| --- | --- | --- | --- | --- |
| `GET /inventory` | None | All inventory items and count | None | Browser table refresh, `python -m inventory.cli list` |
| `GET /inventory/<id>` | Path `id` | One item or `404` | None | Row `View`, `python -m inventory.cli show 1` |
| `POST /inventory` | JSON `product_name`, `price`, `stock`, optional `barcode`, `brands`, `ingredients_text`, `lookup_external` | Created item and generated `id` | Appends one item to the array | Add form, `python -m inventory.cli add ...` |
| `PATCH /inventory/<id>` | Path `id`, JSON fields such as `price`, `stock`, `product_name`, `barcode`, optional `lookup_external` | Updated item or `404` | Updates one array item | Row `Save`, `python -m inventory.cli update 1 ...` |
| `DELETE /inventory/<id>` | Path `id` | Deleted item or `404` | Removes one item from the array | Row `Delete`, `python -m inventory.cli delete 1` |
| `GET /openfoodfacts` | Query `barcode` or `name` | Normalized Open Food Facts product | None unless reused in `POST` or `PATCH` | Lookup form, `python -m inventory.cli find ...` |

The seed array lives in `inventory/storage.py` and includes records like:

```python
{
    "id": 2,
    "barcode": "737628064502",
    "product_name": "Organic Almond Milk",
    "brands": "Silk",
    "ingredients_text": "Filtered water, almonds, cane sugar, sea salt.",
    "price": 4.49,
    "stock": 24,
}
```

## Setup

```bash
pipenv install --dev
pipenv shell
flask --app app run --debug
```

Open `http://127.0.0.1:5000` for the web interface.

## API Examples

```bash
curl http://127.0.0.1:5000/inventory
curl http://127.0.0.1:5000/inventory/1
curl -X POST http://127.0.0.1:5000/inventory \
  -H "Content-Type: application/json" \
  -d '{"product_name":"Organic Soup","price":3.25,"stock":10}'
curl -X PATCH http://127.0.0.1:5000/inventory/1 \
  -H "Content-Type: application/json" \
  -d '{"price":8.99,"stock":4}'
curl -X DELETE http://127.0.0.1:5000/inventory/1
curl "http://127.0.0.1:5000/openfoodfacts?barcode=3017620422003"
```

To enrich an item during creation:

```bash
curl -X POST http://127.0.0.1:5000/inventory \
  -H "Content-Type: application/json" \
  -d '{"barcode":"3017620422003","price":6.99,"stock":8,"lookup_external":true}'
```

## CLI Examples

Start Flask first, then run:

```bash
python -m inventory.cli list
python -m inventory.cli show 1
python -m inventory.cli add --name "Organic Soup" --price 3.25 --stock 10
python -m inventory.cli add --name "Almond Milk" --barcode 737628064502 --price 4.49 --stock 12 --lookup-external
python -m inventory.cli update 1 --price 8.99 --stock 4
python -m inventory.cli delete 1
python -m inventory.cli find --barcode 3017620422003
python -m inventory.cli find --name "organic almond milk"
```

Use a different API server with:

```bash
python -m inventory.cli --api-base-url http://127.0.0.1:8000 list
```

## Testing

```bash
pytest
```

Tests cover API CRUD routes, CLI command-to-route mapping, and Open Food Facts interactions with mocked API responses.

## Open Food Facts Notes

Barcode lookup uses the current Open Food Facts v3 product endpoint:

`https://world.openfoodfacts.org/api/v3/product/{code}`

Name lookup uses the legacy search endpoint so the CLI and UI can search by product name. Network failures, missing products, and invalid inputs return JSON errors from Flask.

Official references:

- https://openfoodfacts.github.io/documentation/docs/Product-Opener/v3/products/get-api-v3-product-code/
- https://openfoodfacts.github.io/openfoodfacts-server/api/

## GitHub

```bash
git init
git add .
git commit -m "Build Flask inventory manager"
git branch -M main
git remote add origin <your-github-repo-url>
git push -u origin main
```
