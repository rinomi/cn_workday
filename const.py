"""常量。"""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "cn_workday"
NAME: Final = "中国工作日"

API_URL: Final = "https://timor.tech/api/holiday/year/{year}/"
# 接口拒绝无浏览器标识的请求（403）
USER_AGENT: Final = "Mozilla/5.0 (compatible; HomeAssistant-cn_workday/0.1)"
REQUEST_TIMEOUT: Final = 15
UPDATE_INTERVAL: Final = timedelta(hours=12)

STORAGE_KEY: Final = f"{DOMAIN}.cache"
STORAGE_VERSION: Final = 1

SERVICE_CHECK_DATE: Final = "check_date"
ATTR_CHECK_DATE: Final = "check_date"

TODAY_ENTITY_ID: Final = "binary_sensor.cn_workday_today"
TOMORROW_ENTITY_ID: Final = "binary_sensor.cn_workday_tomorrow"
NEXT_HOLIDAY_ENTITY_ID: Final = "sensor.cn_workday_next_holiday"
CALENDAR_ENTITY_ID: Final = "calendar.cn_workday_holidays"
