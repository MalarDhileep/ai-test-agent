from playwright.sync_api import expect


def test_six_products_shown(logged_in):
    expect(logged_in.items).to_have_count(6)


def test_add_to_cart_updates_badge(logged_in):
    logged_in.add_to_cart("sauce-labs-backpack")
    logged_in.add_to_cart("sauce-labs-bike-light")
    expect(logged_in.cart_badge).to_have_text("2")


def test_remove_from_cart_clears_badge(logged_in):
    logged_in.add_to_cart("sauce-labs-backpack")
    logged_in.remove_from_cart("sauce-labs-backpack")
    expect(logged_in.cart_badge).to_have_count(0)


def test_sort_price_low_to_high(logged_in):
    logged_in.sort_by("lohi")
    prices = logged_in.price_values()
    assert prices == sorted(prices)


def test_checkout_complete(logged_in, page):
    logged_in.add_to_cart("sauce-labs-backpack")
    logged_in.checkout("Malar", "QA", "600001")
    page.locator("[data-test='finish']").click()
    expect(page.locator("[data-test='complete-header']")).to_have_text("Thank you for your order!")


def test_checkout_requires_first_name(logged_in, page):
    logged_in.add_to_cart("sauce-labs-backpack")
    logged_in.checkout("", "QA", "600001")
    expect(page.locator("[data-test='error']")).to_contain_text("First Name is required")
