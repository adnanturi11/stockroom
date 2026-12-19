"""Playwright end-to-end tests: a real browser uses the whole stack (Nginx -> Flask -> PostgreSQL)."""
import uuid

from playwright.sync_api import Page, expect


def add_product(page: Page, name: str, sku: str, qty: int, price: str):
    page.fill("#f-name", name)
    page.fill("#f-sku", sku)
    page.fill("#f-qty", str(qty))
    page.fill("#f-price", price)
    page.click("#f-add")


def test_page_loads(page: Page):
    page.goto("/")
    expect(page).to_have_title("Stockroom")
    expect(page.locator("h1")).to_have_text("Stockroom")


def test_add_product_appears_in_table(page: Page):
    sku = "E2E-" + uuid.uuid4().hex[:6].upper()
    page.goto("/")
    add_product(page, "Playwright Pen", sku, 12, "9.99")
    expect(page.locator("#msg")).to_have_text("Product added.")
    row = page.locator("tbody tr", has_text=sku)
    expect(row).to_have_count(1)
    expect(row).to_contain_text("Playwright Pen")
    expect(row).to_contain_text("9.99")


def test_low_stock_and_quantity_buttons(page: Page):
    sku = "LOW-" + uuid.uuid4().hex[:6].upper()
    page.goto("/")
    add_product(page, "Low Item", sku, 4, "1")
    row = page.locator("tbody tr", has_text=sku)
    expect(row).to_have_class("low")                      # below 5 -> flagged
    row.get_by_role("button", name="+1").click()
    expect(page.locator("tbody tr", has_text=sku).locator("td").nth(2)).to_have_text("5")
    expect(page.locator("tbody tr", has_text=sku)).not_to_have_class("low")


def test_duplicate_sku_shows_error(page: Page):
    sku = "DUP-" + uuid.uuid4().hex[:6].upper()
    page.goto("/")
    add_product(page, "First", sku, 1, "1")
    expect(page.locator("#msg")).to_have_text("Product added.")
    add_product(page, "Second", sku, 1, "1")
    expect(page.locator("#msg")).to_have_text("that SKU already exists")


def test_delete_product(page: Page):
    sku = "DEL-" + uuid.uuid4().hex[:6].upper()
    page.goto("/")
    add_product(page, "To delete", sku, 1, "1")
    row = page.locator("tbody tr", has_text=sku)
    expect(row).to_have_count(1)
    row.get_by_role("button", name="Delete").click()
    expect(page.locator("tbody tr", has_text=sku)).to_have_count(0)
