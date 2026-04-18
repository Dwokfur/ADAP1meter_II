import logging
import re
import aiohttp
import async_timeout
from datetime import datetime, timedelta

from homeassistant.const import EntityCategory
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
    UpdateFailed,
)
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .product_config import get_product_sensors, get_product_name

from homeassistant.components.sensor import SensorEntity, SensorStateClass, SensorDeviceClass

_LOGGER = logging.getLogger(__name__)
SCAN_INTERVAL = timedelta(seconds=10)


async def async_setup_entry(hass, config_entry, async_add_entities):
    config_data = {**config_entry.data, **config_entry.options}
    prefix = config_data.get("prefix", "")
    product_type = config_data.get("product_type", "default_type")
    
    # ------------------------
    # URL logika
    # ------------------------
    url = config_data.get("url")
    if not url:
        host = config_data.get("host", "okosvillanyora.local")
        port = config_data.get("port", 8989)
        url = f"http://{host}:{port}/json"
    
    entry_id = config_entry.entry_id
    device_id = f"ada_p1_meter_{entry_id}_{product_type}"

    product_sensors = get_product_sensors(product_type)
    product_name = get_product_name(product_type)

    async def async_update_data():
        try:
            async with aiohttp.ClientSession() as session:
                async with async_timeout.timeout(10):
                    async with session.get(url) as response:
                        return await response.json()
        except Exception as err:
            raise UpdateFailed(f"Error fetching data from {url}: {err}") from err

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name=f"{prefix} {product_name} coordinator",
        update_method=async_update_data,
        update_interval=SCAN_INTERVAL,
    )

    await coordinator.async_config_entry_first_refresh()

    sensors = []
    for sensor_key, sensor_config in product_sensors.items():
        unique_id = f"{entry_id}_{product_type}_{sensor_key}"
        sensors.append(
            Ada12Sensor(
                coordinator=coordinator,
                product_type=product_type,
                sensor_key=sensor_key,
                sensor_config=sensor_config,
                unique_id=unique_id,
                prefix=prefix,
                name=f"{prefix} {product_name} {sensor_config['friendly_name']}",
                device_id=device_id,
            )
        )

    async_add_entities(sensors)


class Ada12Sensor(CoordinatorEntity, SensorEntity):
    ENERGY_SENSORS = ["active_import_energy_total", "active_export_energy_total"]

    def __init__(self, coordinator, product_type, sensor_key, sensor_config, unique_id, prefix, name, device_id):
        super().__init__(coordinator)
        self._product_type = product_type
        self._sensor_key = sensor_key
        self._sensor_config = sensor_config
        self._unique_id = unique_id
        self._prefix = prefix
        self._name = name
        self._device_id = device_id
        self._attr_icon = sensor_config["icon"]
        self._extra_attrs = {"uid": unique_id}

        # Energy panelhez szükséges beállítás
        state_class = sensor_config.get("state_class")
        if state_class == "total_increasing" or sensor_key in self.ENERGY_SENSORS:
            self._attr_device_class = SensorDeviceClass.ENERGY
            self._attr_state_class = SensorStateClass.TOTAL_INCREASING
            self._attr_native_unit_of_measurement = "kWh"
        elif state_class == "measurement":
            self._attr_state_class = SensorStateClass.MEASUREMENT
            unit = sensor_config.get("unit", "")
            self._attr_native_unit_of_measurement = unit
            if unit == "kW":
                self._attr_device_class = SensorDeviceClass.POWER
        elif sensor_config.get("unit"):
            self._attr_native_unit_of_measurement = sensor_config["unit"]

        # Timestamp sensor: HA will display as a proper timestamp
        if sensor_key == "timestamp":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP

        # Serial number is informational; mark as diagnostic to avoid chart clutter
        if sensor_key == "meter_serial_number":
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def name(self):
        return self._name

    @property
    def unique_id(self):
        return self._unique_id

    @property
    def device_info(self):
        return {
            "identifiers": {(DOMAIN, self._device_id)},
            "name": f"{self._prefix} {self._product_type}",
            "manufacturer": "ADA",
            "model": self._product_type,
        }

    def _parse_device_timestamp(self, value: str):
        """Parse device timestamp like 'YYMMDDHHmmssW' as local time and return aware datetime."""
        if not isinstance(value, str):
            return None
        m = re.match(r"^(\d{12})", value)
        if not m:
            return None
        try:
            naive_local = datetime.strptime(m.group(1), "%y%m%d%H%M%S")
        except ValueError:
            return None
        return naive_local.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE)

    @property
    def native_value(self):
        data = self.coordinator.data or {}
        if self._sensor_key not in data:
            return None
        raw = data[self._sensor_key]
        if self._sensor_key == "timestamp":
            return self._parse_device_timestamp(raw)
        return raw

    @property
    def extra_state_attributes(self):
        return self._extra_attrs
