from unittest.mock import patch

from inventory import cli


def test_cli_list_triggers_get_inventory(capsys):
    with patch("inventory.cli.request_json", return_value={"data": []}) as request:
        exit_code = cli.main(["--api-base-url", "http://test", "list"])

    assert exit_code == 0
    request.assert_called_once_with("GET", "/inventory", "http://test")
    assert '"data": []' in capsys.readouterr().out


def test_cli_add_triggers_post_inventory():
    with patch("inventory.cli.request_json", return_value={"data": {"id": 4}}) as request:
        exit_code = cli.main(
            [
                "--api-base-url",
                "http://test",
                "add",
                "--name",
                "Organic Soup",
                "--price",
                "3.25",
                "--stock",
                "10",
                "--barcode",
                "123",
                "--lookup-external",
            ]
        )

    assert exit_code == 0
    request.assert_called_once_with(
        "POST",
        "/inventory",
        "http://test",
        {
            "product_name": "Organic Soup",
            "price": 3.25,
            "stock": 10,
            "barcode": "123",
            "lookup_external": True,
        },
    )


def test_cli_update_requires_at_least_one_field(capsys):
    exit_code = cli.main(["update", "1"])

    assert exit_code == 1
    assert "Provide at least one field" in capsys.readouterr().err


def test_cli_update_triggers_patch_inventory():
    with patch("inventory.cli.request_json", return_value={"data": {"id": 1}}) as request:
        exit_code = cli.main(
            [
                "--api-base-url",
                "http://test",
                "update",
                "1",
                "--price",
                "8.99",
                "--stock",
                "3",
            ]
        )

    assert exit_code == 0
    request.assert_called_once_with(
        "PATCH",
        "/inventory/1",
        "http://test",
        {"price": 8.99, "stock": 3, "lookup_external": False},
    )


def test_cli_delete_triggers_delete_inventory():
    with patch("inventory.cli.request_json", return_value={"message": "deleted"}) as request:
        exit_code = cli.main(["--api-base-url", "http://test", "delete", "2"])

    assert exit_code == 0
    request.assert_called_once_with("DELETE", "/inventory/2", "http://test")


def test_cli_find_triggers_openfoodfacts_lookup():
    with patch("inventory.cli.request_json", return_value={"data": {}}) as request:
        exit_code = cli.main(
            ["--api-base-url", "http://test", "find", "--barcode", "123"]
        )

    assert exit_code == 0
    request.assert_called_once_with(
        "GET",
        "/openfoodfacts?barcode=123",
        "http://test",
    )
