"""从 timor.tech 获取节假日安排，持久化缓存，接口不可用时继续使用缓存。"""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import API_URL, DOMAIN, REQUEST_TIMEOUT, STORAGE_KEY, STORAGE_VERSION, UPDATE_INTERVAL, USER_AGENT
from .model import DayInfo, HolidayEvent, build_events, classify, parse_year

_LOGGER = logging.getLogger(__name__)

ISSUE_NO_DATA = "no_official_data"

type Years = dict[int, dict[str, dict[str, Any]]]


class HolidayCoordinator(DataUpdateCoordinator[Years]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=UPDATE_INTERVAL)
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.years: Years = {}
        self.fetched_at: dict[int, str] = {}
        self.last_error: str | None = None
        self.last_success: datetime | None = None

    async def async_load_cache(self) -> None:
        raw = await self._store.async_load() or {}
        for key, value in (raw.get("years") or {}).items():
            try:
                self.years[int(key)] = parse_year({"code": 0, "holiday": value["holiday"]})
            except (KeyError, TypeError, ValueError) as err:
                _LOGGER.warning("忽略损坏的 %s 年节假日缓存：%s", key, err)
                continue
            self.fetched_at[int(key)] = value.get("fetched_at")
        self.data = dict(self.years)

    def has_year(self, year: int) -> bool:
        return bool(self.years.get(year))

    @staticmethod
    def today() -> date:
        return dt_util.now().date()

    def day_info(self, day: date) -> DayInfo:
        return classify(day, self.years)

    def next_holiday(self, day: date) -> HolidayEvent | None:
        """day 之后开始的第一个假期（不含正在进行的假期）。"""
        return next((e for e in build_events(self.years) if not e.workday and e.start > day), None)

    async def _async_update_data(self) -> Years:
        now = dt_util.now()
        today = now.date()
        session = async_get_clientsession(self.hass)
        attempted = 0
        errors: list[str] = []
        for year in (today.year - 1, today.year, today.year + 1):
            # 往年安排不会再变，有缓存就不再请求
            if year < today.year and self.has_year(year):
                continue
            attempted += 1
            try:
                data = await self._fetch(session, year)
            except (aiohttp.ClientError, TimeoutError, ValueError) as err:
                errors.append(f"{year} 年：{err}")
                continue
            # 已公布的安排不被空响应覆盖
            if data or not self.has_year(year):
                self.years[year] = data
            self.fetched_at[year] = now.isoformat()
        self.last_error = "；".join(errors) or None
        if attempted and len(errors) < attempted:
            self.last_success = now
        if errors:
            _LOGGER.warning("获取节假日安排失败，继续使用缓存：%s", self.last_error)
        await self._store.async_save({
            "years": {
                str(y): {"fetched_at": self.fetched_at.get(y), "holiday": d} for y, d in self.years.items()
            },
        })
        self._sync_issue(today.year)
        return dict(self.years)

    async def _fetch(self, session: aiohttp.ClientSession, year: int) -> dict[str, dict[str, Any]]:
        async with session.get(
            API_URL.format(year=year),
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
        ) as resp:
            if resp.status != 200:
                raise ValueError(f"HTTP {resp.status}")
            payload = await resp.json(content_type=None)
        return parse_year(payload)

    def _sync_issue(self, year: int) -> None:
        if self.has_year(year):
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_NO_DATA)
            return
        ir.async_create_issue(
            self.hass, DOMAIN, ISSUE_NO_DATA,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_NO_DATA,
            translation_placeholders={"year": str(year), "error": self.last_error or "接口返回该年尚无安排"},
        )
