import pytest

from inventory.app import create_app
from inventory.storage import reset_inventory


@pytest.fixture
def app():
    reset_inventory()
    flask_app = create_app({"TESTING": True})
    yield flask_app
    reset_inventory()


@pytest.fixture
def client(app):
    return app.test_client()
