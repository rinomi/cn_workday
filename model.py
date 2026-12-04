"""纯逻辑：解析 timor.tech 节假日数据、判断某天是否工作日、生成日历事件（不依赖 HA）。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

KIND_WORKDAY = "workday"
KIND_WEEKEND = "weekend"
KIND_HOLIDAY = "holiday"
KIND_ADJUSTED = "adjusted_workday"

KIND_LABELS = {
    KIND_WORKDAY: "工作日",
    KIND_WEEKEND: "周末",
    KIND_HOLIDAY: "法定节假日",
    KIND_ADJUSTED: "调休补班",
}

FESTIVALS = ("元旦", "春节", "清明节", "劳动节", "端午节", "中秋节", "国庆节")

# 年份 -> {"MM-DD": 接口原始条目}；空字典表示该年安排尚未公布
YearData = Mapping[int, Mapping[str, Mapping[str, Any]]]


@dataclass(frozen=True)
class DayInfo:
    day: date
    workday: bool
    kind: str
    name: str | None
    official: bool
    """当年放假安排是否可用；为 False 时按周一至周五推断。"""

    def as_dict(self) -> dict[str, Any]:
        return {
            "date": self.day.isoformat(),
            "workday": self.workday,
            "day_type": self.kind,
            "day_type_label": KIND_LABELS[self.kind],
            "name": self.name,
            "official_data": self.official,
        }


@dataclass(frozen=True)
class HolidayEvent:
    start: date
    end: date
    """不含（全天事件的次日）。"""
    summary: str
    description: str
    workday: bool


def parse_year(payload: Any) -> dict[str, dict[str, Any]]:
    """校验 /api/holiday/year/<年> 的响应，返回 {"MM-DD": 条目}。"""
    if not isinstance(payload, dict) or payload.get("code") != 0:
        raise ValueError(f"接口返回异常：{str(payload)[:200]}")
    holiday = payload.get("holiday")
    if not isinstance(holiday, dict):
        raise ValueError("接口响应缺少 holiday 字段")
    result: dict[str, dict[str, Any]] = {}
    for key, item in holiday.items():
        if not isinstance(item, dict) or not isinstance(item.get("holiday"), bool):
            raise ValueError(f"无法识别的条目：{key}")
        date.fromisoformat(item["date"])
        result[key] = item
    return result


def classify(day: date, years: YearData) -> DayInfo:
    data = years.get(day.year)
    if data:
        item = data.get(day.strftime("%m-%d"))
        if item is not None:
            if item["holiday"]:
                return DayInfo(day, False, KIND_HOLIDAY, item.get("name"), True)
            return DayInfo(day, True, KIND_ADJUSTED, item.get("name"), True)
    weekday = day.weekday() < 5
    return DayInfo(day, weekday, KIND_WORKDAY if weekday else KIND_WEEKEND, None, bool(data))


def _festival(name: str) -> str:
    if name == "除夕" or name.startswith("初"):
        return "春节"
    return name


def _block_title(names: list[str]) -> str:
    found = [f for f in FESTIVALS if f in {_festival(n) for n in names}]
    return "、".join(found) if found else _festival(names[0])


def build_events(years: YearData) -> list[HolidayEvent]:
    """连续放假日合并为一个假期事件；调休补班每天一个事件。"""
    items = sorted(
        ((date.fromisoformat(item["date"]), item) for data in years.values() for item in data.values()),
        key=lambda pair: pair[0],
    )
    events: list[HolidayEvent] = []
    block: list[tuple[date, Mapping[str, Any]]] = []

    def flush() -> None:
        if not block:
            return
        first, last = block[0][0], block[-1][0]
        title = _block_title([str(i.get("name") or "节假日") for _, i in block])
        events.append(HolidayEvent(
            first, last + timedelta(days=1), f"{title}假期（休）",
            f"放假 {len(block)} 天：{first:%m月%d日} 至 {last:%m月%d日}", False,
        ))
        block.clear()

    for day, item in items:
        if item["holiday"]:
            if block and day - block[-1][0] != timedelta(days=1):
                flush()
            block.append((day, item))
            continue
        flush()
        name = str(item.get("name") or "调休补班")
        events.append(HolidayEvent(day, day + timedelta(days=1), f"{name}（班）", "调休补班，按工作日上班", True))
    flush()
    return events
