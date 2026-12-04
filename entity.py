"""实体公共部分。"""

from __future__ import annotations

from datetime import datetime

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, NAME
from .coordinator import HolidayCoordinator


class CnWorkdayEntity(CoordinatorEntity[HolidayCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: HolidayCoordinator, entry: ConfigEntry, key: str, entity_id: str) -> None:
        super().__init__(coordinator)
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=NAME,
            manufacturer="timor.tech",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://timor.tech/api/holiday",
        )
        self.entity_id = entity_id

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # 日期变化时状态随之变化，零点刷新
        self.async_on_remove(
            async_track_time_change(self.hass, self._midnight, hour=0, minute=0, second=0)
        )

    @callback
    def _midnight(self, _now: datetime) -> None:
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        # 接口失败时仍使用缓存或按周一至周五推断，实体始终可用
        return True
