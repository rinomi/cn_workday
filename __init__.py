"""中国工作日：基于 timor.tech 节假日安排（含调休补班）提供工作日实体与节假日日历。"""

from __future__ import annotations

import voluptuous as vol

from homeassistant.components.binary_sensor import DOMAIN as BINARY_SENSOR_DOMAIN
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.helpers import config_validation as cv, service
from homeassistant.helpers.typing import ConfigType

from .const import ATTR_CHECK_DATE, DOMAIN, SERVICE_CHECK_DATE
from .coordinator import HolidayCoordinator

PLATFORMS = [Platform.BINARY_SENSOR, Platform.CALENDAR, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type CnWorkdayConfigEntry = ConfigEntry[HolidayCoordinator]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    # 与 HA workday 的 check_date 调用方式和返回结构一致，便于其他集成互换使用
    service.async_register_platform_entity_service(
        hass,
        DOMAIN,
        SERVICE_CHECK_DATE,
        entity_domain=BINARY_SENSOR_DOMAIN,
        schema={vol.Optional(ATTR_CHECK_DATE): cv.date},
        func="async_check_date",
        supports_response=SupportsResponse.ONLY,
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: CnWorkdayConfigEntry) -> bool:
    coordinator = HolidayCoordinator(hass, entry)
    await coordinator.async_load_cache()
    entry.runtime_data = coordinator
    if coordinator.has_year(coordinator.today().year):
        # 有缓存时不阻塞启动，后台刷新
        entry.async_create_background_task(hass, coordinator.async_refresh(), f"{DOMAIN}_refresh")
    else:
        await coordinator.async_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CnWorkdayConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
