from dataclasses import asdict, dataclass
from typing import Any, Optional, Union

from models.enums import Gender, Period

Number = Union[int, float]


@dataclass
class LogRequest:
    type: str
    minutes: Number


@dataclass
class ActivityRequest:
    name: str
    calories_per_60_min: Number


@dataclass
class PeriodRequest:
    period: Period


@dataclass
class UserRequest:
    age: Number
    gender: Gender
    weight_kg: Number
    height_cm: Number
    goal: str


@dataclass
class MacrosQuery:
    age: Number
    gender: Gender
    weight_kg: Number
    height_cm: Number
    activity: str
    goal: str


@dataclass
class LogResponse:
    type: str
    minutes: Number
    calories: int
    logged_at: str
    weekly_calories: int
    weekly_goal: int
    goal_reached: bool


@dataclass
class ActivityResponse:
    name: str
    calories_per_60_min: Number


@dataclass
class CaloriesLog:
    type: str
    minutes: Number
    logged_at: str
    calories: int


@dataclass
class CaloriesResponse:
    period: Period
    window_from: str
    to: str
    total_calories: int
    count: int
    logs: list[CaloriesLog]

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["period"] = self.period.value
        result["from"] = result.pop("window_from")
        return result


@dataclass
class UserProfileResponse:
    age: Number
    gender: Gender
    weight_kg: Number
    height_cm: Number
    goal: str


@dataclass
class TargetsResponse:
    period: Period
    calories_burned: int
    weekly_calories: int
    activity_level: str
    activity: str
    daily_targets: Optional[dict[str, Any]]
    bmr: Optional[Number]
    tdee: Optional[Number]


@dataclass
class RequestStatsResponse:
    count: int
    last_path: str
    last_seconds: float


@dataclass
class ErrorResponse:
    error: str


@dataclass
class ActivityRecord:
    name: str
    calories_per_60_min: Number


@dataclass
class LogRow:
    type: str
    minutes: Number
    logged_at: str


@dataclass
class ActivityLogged:
    event: str
    type: str
    minutes: Number
    calories: int
    at: str


@dataclass
class WeeklyGoalReached:
    event: str
    calories: int
    goal: int
    at: str


@dataclass
class UserRecord:
    age: Number
    gender: Gender
    weight_kg: Number
    height_cm: Number
    goal: str
