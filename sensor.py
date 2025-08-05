import requests
from homeassistant.components.sensor import SensorEntity
from homeassistant.const import CONF_URL, CONF_API_KEY
import logging
from collections import defaultdict

from . import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    """Set up Grocy product, stock, and barcode sensors."""
    api_url = hass.data[DOMAIN]["api_url"]
    api_key = hass.data[DOMAIN]["api_key"]
    headers = {"GROCY-API-KEY": api_key, "accept": "application/json"}

    try:
        products_resp = await hass.async_add_executor_job(
            lambda: requests.get(f"{api_url}/objects/products", headers=headers, verify=False)
        )
        products = products_resp.json()

        stock_resp = await hass.async_add_executor_job(
            lambda: requests.get(f"{api_url}/objects/stock", headers=headers, verify=False)
        )
        stock_entries = stock_resp.json()

        barcodes_resp = await hass.async_add_executor_job(
            lambda: requests.get(f"{api_url}/objects/product_barcodes_view", headers=headers, verify=False)
        )
        barcodes = barcodes_resp.json()

    except Exception as e:
        _LOGGER.error("Failed to fetch products/stock/barcodes: %s", e)
        products, stock_entries, barcodes = [], [], []

    # Index lookups
    product_lookup = {p["id"]: p for p in products}
    stock_by_product = defaultdict(list)
    for stock in stock_entries:
        stock_by_product[stock["product_id"]].append(stock)
    barcodes_by_product = defaultdict(list)
    for bc in barcodes:
        barcodes_by_product[bc["product_id"]].append(bc)

    entities = []

    # Create product sensors
    for product in products:
        entities.append(GrocyProductSensor(product))

    # Create stock sensors
    for stock in stock_entries:
        product = product_lookup.get(stock["product_id"])
        if product:
            entities.append(GrocyStockSensor(stock, product))

    # Create barcode sensors
    for product_id, barcode_list in barcodes_by_product.items():
        product = product_lookup.get(product_id)
        if product:
            for bc in barcode_list:
                entities.append(GrocyBarcodeSensor(bc, product))

    async_add_entities(entities, update_before_add=True)


class GrocyProductSensor(SensorEntity):
    """Represents a Grocy Product."""

    def __init__(self, product):
        self._product = product
        self._attr_name = f"Product: {product['name']}"
        self._attr_unique_id = f"grocy_product_{product['id']}"
        self._state = "active" if product.get("active", 1) == 1 else "inactive"

    @property
    def state(self):
        return self._state

    @property
    def extra_state_attributes(self):
        return dict(self._product)

    @property
    def device_info(self):
        return {
            "identifiers": {("grocy_products", self._product["id"])},
            "name": self._product["name"],
            "manufacturer": "Grocy",
            "model": "Product",
        }


class GrocyStockSensor(SensorEntity):
    """Represents a Grocy Stock entry."""

    def __init__(self, stock_entry, product):
        self._stock_entry = stock_entry
        self._product = product
        self._attr_name = f"Stock: {product['name']} ({stock_entry['id']})"
        self._attr_unique_id = f"grocy_stock_{stock_entry['id']}"
        self._state = stock_entry.get("amount", 0)

    @property
    def state(self):
        return self._state

    @property
    def extra_state_attributes(self):
        return dict(self._stock_entry)

    @property
    def device_info(self):
        return {
            "identifiers": {("grocy_products", self._product["id"])},
            "name": self._product["name"],
            "manufacturer": "Grocy",
            "model": "Stock Entry",
        }


class GrocyBarcodeSensor(SensorEntity):
    """Represents a Grocy Barcode entry."""

    def __init__(self, barcode_entry, product):
        self._barcode_entry = barcode_entry
        self._product = product
        self._attr_name = f"Barcode: {product['name']} ({barcode_entry['id']})"
        self._attr_unique_id = f"grocy_barcode_{barcode_entry['id']}"
        self._state = barcode_entry.get("barcode")

    @property
    def state(self):
        return self._state

    @property
    def extra_state_attributes(self):
        return dict(self._barcode_entry)

    @property
    def device_info(self):
        return {
            "identifiers": {("grocy_products", self._product["id"])},
            "name": self._product["name"],
            "manufacturer": "Grocy",
            "model": "Barcode Entry",
        }
