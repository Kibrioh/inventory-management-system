"""Command line client for the inventory Flask API."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen


DEFAULT_API_BASE_URL = os.getenv("INVENTORY_API_BASE_URL", "http://127.0.0.1:5000")


class CliError(Exception):
    """Raised for user-facing CLI failures."""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inventory API command line client")
    parser.add_argument(
        "--api-base-url",
        default=DEFAULT_API_BASE_URL,
        help="Base URL for the running Flask API",
    )

    subcommands = parser.add_subparsers(dest="command", required=True)

    list_parser = subcommands.add_parser("list", help="Fetch all inventory items")
    list_parser.set_defaults(handler=_handle_list)

    show_parser = subcommands.add_parser("show", help="Fetch one inventory item")
    show_parser.add_argument("item_id", type=int)
    show_parser.set_defaults(handler=_handle_show)

    add_parser = subcommands.add_parser("add", help="Add a new inventory item")
    add_parser.add_argument("--name", dest="product_name", required=True)
    add_parser.add_argument("--price", type=float, required=True)
    add_parser.add_argument("--stock", type=int, required=True)
    add_parser.add_argument("--barcode")
    add_parser.add_argument("--brands")
    add_parser.add_argument("--ingredients", dest="ingredients_text")
    add_parser.add_argument("--lookup-external", action="store_true")
    add_parser.set_defaults(handler=_handle_add)

    update_parser = subcommands.add_parser("update", help="Update price or stock")
    update_parser.add_argument("item_id", type=int)
    update_parser.add_argument("--price", type=float)
    update_parser.add_argument("--stock", type=int)
    update_parser.add_argument("--name", dest="product_name")
    update_parser.add_argument("--barcode")
    update_parser.add_argument("--lookup-external", action="store_true")
    update_parser.set_defaults(handler=_handle_update)

    delete_parser = subcommands.add_parser("delete", help="Delete an item")
    delete_parser.add_argument("item_id", type=int)
    delete_parser.set_defaults(handler=_handle_delete)

    find_parser = subcommands.add_parser(
        "find",
        help="Find a product from Open Food Facts",
    )
    lookup_group = find_parser.add_mutually_exclusive_group(required=True)
    lookup_group.add_argument("--barcode")
    lookup_group.add_argument("--name")
    find_parser.set_defaults(handler=_handle_find)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        return args.handler(args)
    except CliError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


def request_json(
    method: str,
    path: str,
    api_base_url: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    url = urljoin(api_base_url.rstrip("/") + "/", path.lstrip("/"))
    body = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    request = Request(url, data=body, headers=headers, method=method)
    try:
        with urlopen(request, timeout=10) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except HTTPError as exc:
        message = _read_error_message(exc)
        raise CliError(f"{exc.code}: {message}") from exc
    except (TimeoutError, URLError) as exc:
        raise CliError(
            f"Could not connect to API at {api_base_url}. Start Flask first."
        ) from exc


def _handle_list(args: argparse.Namespace) -> int:
    response = request_json("GET", "/inventory", args.api_base_url)
    _print_json(response)
    return 0


def _handle_show(args: argparse.Namespace) -> int:
    response = request_json("GET", f"/inventory/{args.item_id}", args.api_base_url)
    _print_json(response)
    return 0


def _handle_add(args: argparse.Namespace) -> int:
    payload = _drop_empty(
        {
            "product_name": args.product_name,
            "price": args.price,
            "stock": args.stock,
            "barcode": args.barcode,
            "brands": args.brands,
            "ingredients_text": args.ingredients_text,
            "lookup_external": args.lookup_external,
        }
    )
    response = request_json("POST", "/inventory", args.api_base_url, payload)
    _print_json(response)
    return 0


def _handle_update(args: argparse.Namespace) -> int:
    payload = _drop_empty(
        {
            "product_name": args.product_name,
            "price": args.price,
            "stock": args.stock,
            "barcode": args.barcode,
            "lookup_external": args.lookup_external,
        }
    )
    if payload == {"lookup_external": False} or not payload:
        raise CliError("Provide at least one field to update.")

    response = request_json(
        "PATCH",
        f"/inventory/{args.item_id}",
        args.api_base_url,
        payload,
    )
    _print_json(response)
    return 0


def _handle_delete(args: argparse.Namespace) -> int:
    response = request_json("DELETE", f"/inventory/{args.item_id}", args.api_base_url)
    _print_json(response)
    return 0


def _handle_find(args: argparse.Namespace) -> int:
    params = urlencode(_drop_empty({"barcode": args.barcode, "name": args.name}))
    response = request_json("GET", f"/openfoodfacts?{params}", args.api_base_url)
    _print_json(response)
    return 0


def _drop_empty(data: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in data.items() if value not in (None, "")}


def _print_json(data: dict[str, Any]) -> None:
    print(json.dumps(data, indent=2, sort_keys=True))


def _read_error_message(exc: HTTPError) -> str:
    raw = exc.read().decode("utf-8", errors="replace")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return raw or exc.reason
    return data.get("error") or raw or exc.reason


if __name__ == "__main__":
    raise SystemExit(main())
