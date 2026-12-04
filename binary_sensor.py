"""今天是否工作日（含法定节假日与调休补班）。"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceResponse
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import TODAY_ENTITY_ID, TOMORROW_ENTITY_ID
from .coordinator import HolidayCoordinator
from .entity import CnWorkdayEntity
from .model import KIND_LABELS


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([WorkdaySensor(entry.runtime_data, entry), TomorrowSensor(entry.runtime_data, entry)])


class WorkdaySensor(CnWorkdayEntity, BinarySensorEntity):
    def __init__(self, coordinator: HolidayCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "today", TODAY_ENTITY_ID)

    @property
    def is_on(self) -> bool:
        return self.coordinator.day_info(self.coordinator.today()).workday

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        c = self.coordinator
        today = c.today()
        info = c.day_info(today)
        tomorrow = c.day_info(today + timedelta(days=1))
        upcoming = c.next_holiday(today)
        return {
            "date": today.isoformat(),
            "day_type": info.kind,
            "day_type_label": KIND_LABELS[info.kind],
            "holiday_name": info.name,
            "official_data": info.official,
            "tomorrow_workday": tomorrow.workday,
            "tomorrow_day_type": tomorrow.kind,
            "tomorrow_name": tomorrow.name,
            "next_holiday": upcoming.summary if upcoming else None,
            "next_holiday_start": upcoming.start.isoformat() if upcoming else None,
            "data_years": sorted(y for y, d in c.years.items() if d),
            "last_success": c.last_success.isoformat() if c.last_success else None,
            "last_error": c.last_error,
        }

    async def async_check_date(self, check_date: date | None = None) -> ServiceResponse:
        return self.coordinator.day_info(check_date or self.coordinator.today()).as_dict()


class TomorrowSensor(CnWorkdayEntity, BinarySensorEntity):
    def __init__(self, coordinator: HolidayCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "tomorrow", TOMORROW_ENTITY_ID)

    def _info(self):
        return self.coordinator.day_info(self.coordinator.today() + timedelta(days=1))

    @property
    def is_on(self) -> bool:
        return self._info().workday

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        info = self._info()
        return {
            "date": info.day.isoformat(),
            "day_type": info.kind,
            "day_type_label": KIND_LABELS[info.kind],
            "holiday_name": info.name,
            "official_data": info.official,
        }
