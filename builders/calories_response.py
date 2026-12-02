from datetime import datetime
from typing import Optional

from models.data import CaloriesLog, CaloriesResponse
from models.enums import Period


class CaloriesResponseBuilder:
    def __init__(self):
        self._period: Optional[Period] = None
        self._window_from: Optional[str] = None
        self._to: Optional[str] = None
        self._total_calories: Optional[int] = None
        self._count: Optional[int] = None
        self._logs: Optional[list[CaloriesLog]] = None

    def set_window(self, period: Period, start: datetime, end: datetime) -> None:
        self._period = period
        self._window_from = start.strftime("%Y-%m-%dT%H:%M:%S")
        self._to = end.strftime("%Y-%m-%dT%H:%M:%S")

    def add_totals(self, total: int, count: int) -> None:
        self._total_calories = total
        self._count = count

    def add_logs(self, logs: list[CaloriesLog]) -> None:
        self._logs = list(logs)

    def get_result(self) -> CaloriesResponse:
        if (
            self._period is None
            or self._window_from is None
            or self._to is None
            or self._total_calories is None
            or self._count is None
            or self._logs is None
        ):
            raise ValueError("calories response is incomplete")

        return CaloriesResponse(
            period=self._period,
            window_from=self._window_from,
            to=self._to,
            total_calories=self._total_calories,
            count=self._count,
            logs=self._logs,
        )
