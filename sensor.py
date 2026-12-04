"""下一个假期。"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import NEXT_HOLIDAY_ENTITY_ID
from .coordinator import HolidayCoordinator
from .entity import CnWorkdayEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([NextHolidaySensor(entry.runtime_data, entry)])


class NextHolidaySensor(CnWorkdayEntity, SensorEntity):
    """状态为假期名称（如「元旦假期」）；不含正在进行中的假期。"""

    def __init__(self, coordinator: HolidayCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "next_holiday", NEXT_HOLIDAY_ENTITY_ID)

    @property
    def native_value(self) -> str | None:
        event = self.coordinator.next_holiday(self.coordinator.today())
        return event.summary.removesuffix("（休）") if event else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        today = self.coordinator.today()
        event = self.coordinator.next_holiday(today)
        if event is None:
            return {"start_date": None, "end_date": None, "days": None, "days_until": None}
        return {
            "start_date": event.start.isoformat(),
            "end_date": (event.end - timedelta(days=1)).isoformat(),
            "days": (event.end - event.start).days,
            "days_until": (event.start - today).days,
        }
