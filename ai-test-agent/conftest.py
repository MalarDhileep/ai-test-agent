import pytest

from pages.login_page import LoginPage
from pages.inventory_page import InventoryPage


@pytest.fixture
def logged_in(page) -> InventoryPage:
    """Opens saucedemo and logs in as standard_user, returns the inventory page."""
    lp = LoginPage(page)
    lp.open()
    lp.login("standard_user", "secret_sauce")
    return InventoryPage(page)
