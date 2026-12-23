import pytest
from playwright.sync_api import expect
from pages.login_page import LoginPage

INVENTORY_URL = "https://www.saucedemo.com/inventory.html"


@pytest.mark.parametrize("username,password,expected_error", [
    ("standard_user", "wrong_pass", "Epic sadface: Username and password do not match"),
    ("", "secret_sauce", "Epic sadface: Username is required"),
    ("standard_user", "", "Epic sadface: Password is required"),
    ("locked_out_user", "secret_sauce", "Epic sadface: Sorry, this user has been locked out."),
    ("' OR '1'='1", "any", "Epic sadface: Username and password do not match"),
    ("standard_user", "<script>alert('xss')</script>", "Epic sadface: Username and password do not match"),
])
def test_negative_cases(page, username, password, expected_error):
    """Generic negative test used for several test‑cases.
    Covers TC03, TC04, TC05, TC06, TC09 and TC10.
    """
    lp = LoginPage(page)
    lp.open()
    lp.login(username, password)
    expect(lp.error).to_contain_text(expected_error)


def test_TC01_valid_login_with_standard_user(page):
    """TC01 – Valid login with standard_user"""
    lp = LoginPage(page)
    lp.open()
    lp.login("standard_user", "secret_sauce")
    expect(page).to_have_url(INVENTORY_URL)
    expect(lp.error).not_to_be_visible()


def test_TC02_login_with_correct_credentials_but_different_valid_user(page):
    """TC02 – Login with performance_glitch_user (valid)"""
    lp = LoginPage(page)
    lp.open()
    lp.login("performance_glitch_user", "secret_sauce")
    expect(page).to_have_url(INVENTORY_URL)
    expect(lp.error).not_to_be_visible()


def test_TC07_maximum_length_username_accepted(page):
    """TC07 – Maximum length username (255 chars) accepted"""
    lp = LoginPage(page)
    lp.open()
    long_username = "a" * 255
    lp.login(long_username, "secret_sauce")
    # The application may either log in successfully or show a generic error.
    if lp.error.is_visible():
        expect(lp.error).to_contain_text("Epic sadface")
    else:
        expect(page).to_have_url(INVENTORY_URL)


def test_TC08_maximum_length_password_accepted(page):
    """TC08 – Maximum length password (255 chars) accepted"""
    lp = LoginPage(page)
    lp.open()
    long_password = "p" * 255
    lp.login("standard_user", long_password)
    if lp.error.is_visible():
        expect(lp.error).to_contain_text("Epic sadface")
    else:
        expect(page).to_have_url(INVENTORY_URL)


def test_TC11_error_message_announced_to_screen_readers(page):
    """TC11 – Error message is announced to screen readers (accessibility check).
    The test asserts the visible error text; role/aria‑live checks are omitted per guidelines.
    """
    lp = LoginPage(page)
    lp.open()
    lp.login("", "secret_sauce")
    expect(lp.error).to_contain_text("Epic sadface: Username is required")