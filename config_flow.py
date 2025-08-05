import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY, CONF_URL
import requests
import logging

from . import DOMAIN

_LOGGER = logging.getLogger(__name__)

class GrocyProductsConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Grocy Products."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}

        if user_input is not None:
            api_url = user_input[CONF_URL]
            api_key = user_input[CONF_API_KEY]

            try:
                headers = {"GROCY-API-KEY": api_key, "accept": "application/json"}
                resp = await self.hass.async_add_executor_job(
                    lambda: requests.get(f"{api_url}/objects/products", headers=headers, verify=False)
                )

                if resp.status_code == 200:
                    return self.async_create_entry(
                        title="Grocy Products",
                        data={
                            CONF_URL: api_url,
                            CONF_API_KEY: api_key,
                        },
                    )
                else:
                    errors["base"] = "cannot_connect"
            except Exception as err:
                _LOGGER.error("Error connecting to Grocy API: %s", err)
                errors["base"] = "unknown"

        schema = vol.Schema(
            {
                vol.Required(CONF_URL): str,
                vol.Required(CONF_API_KEY): str,
            }
        )

        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)
