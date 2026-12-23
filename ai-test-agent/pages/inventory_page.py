from playwright.sync_api import Page


class InventoryPage:
    URL = "https://www.saucedemo.com/inventory.html"

    def __init__(self, page: Page):
        self.page = page
        self.items = page.locator(".inventory_item")
        self.cart_badge = page.locator(".shopping_cart_badge")
        self.cart_link = page.locator(".shopping_cart_link")
        self.sort = page.locator("[data-test='product-sort-container']")
        self.prices = page.locator(".inventory_item_price")

    def add_to_cart(self, product_id: str):
        # product_id like "sauce-labs-backpack"
        self.page.locator(f"[data-test='add-to-cart-{product_id}']").click()

    def remove_from_cart(self, product_id: str):
        self.page.locator(f"[data-test='remove-{product_id}']").click()

    def sort_by(self, value: str):
        # az, za, lohi, hilo
        self.sort.select_option(value)

    def price_values(self) -> list[float]:
        return [float(t.replace("$", "")) for t in self.prices.all_inner_texts()]

    def checkout(self, first: str, last: str, zip_code: str):
        self.cart_link.click()
        self.page.locator("[data-test='checkout']").click()
        self.page.locator("[data-test='firstName']").fill(first)
        self.page.locator("[data-test='lastName']").fill(last)
        self.page.locator("[data-test='postalCode']").fill(zip_code)
        self.page.locator("[data-test='continue']").click()
