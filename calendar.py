"""节假日日历：连续放假合并为一个假期事件，调休补班单独列出。"""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import CALENDAR_ENTITY_ID
from .coordinator import HolidayCoordinator
from .entity import CnWorkdayEntity
from .model import HolidayEvent, build_events


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([HolidayCalendar(entry.runtime_data, entry)])


def _to_event(ev: HolidayEvent) -> CalendarEvent:
    return CalendarEvent(
        start=ev.start,
        end=ev.end,
        summary=ev.summary,
        description=ev.description,
        uid=f"{ev.start.isoformat()}_{'work' if ev.workday else 'rest'}",
    )


class HolidayCalendar(CnWorkdayEntity, CalendarEntity):
    def __init__(self, coordinator: HolidayCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "holidays", CALENDAR_ENTITY_ID)

    @property
    def event(self) -> CalendarEvent | None:
        today = self.coordinator.today()
        current = next((e for e in build_events(self.coordinator.years) if e.end > today), None)
        return _to_event(current) if current else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        return [
            _to_event(e)
            for e in build_events(self.coordinator.years)
            if dt_util.start_of_local_day(e.start) < end_date and dt_util.start_of_local_day(e.end) > start_date
        ]
