from typing import Any, Optional, Union

from models.const import CAL_PER_HOUR, WEEKLY_GOAL
from models.data import (
    ActivityLogged,
    ActivityRecord,
    ActivityRequest,
    ActivityResponse,
    CaloriesLog,
    CaloriesResponse,
    ErrorResponse,
    LogRequest,
    LogResponse,
    LogRow,
    MacrosQuery,
    PeriodRequest,
    RequestStatsResponse,
    TargetsResponse,
    UserProfileResponse,
    UserRecord,
    UserRequest,
    WeeklyGoalReached,
)
from models.enums import Gender, Period

Number = Union[int, float]
NoticeRecord = Union[ActivityLogged, WeeklyGoalReached]


def burned_calories(calories_per_60_min: float, minutes: float) -> int:
    return int(round(calories_per_60_min * minutes / 60))


def create_log_request(activity_type: str, minutes: Number) -> LogRequest:
    return LogRequest(type=activity_type, minutes=minutes)


def create_activity_request(name: str, calories_per_60_min: Number) -> ActivityRequest:
    return ActivityRequest(name=name, calories_per_60_min=calories_per_60_min)


def create_period_request(period: str) -> PeriodRequest:
    return PeriodRequest(period=Period(period))


def create_user_request(
    age: Number,
    gender: str,
    weight_kg: Number,
    height_cm: Number,
    goal: str,
) -> UserRequest:
    return UserRequest(
        age=age,
        gender=Gender(gender),
        weight_kg=weight_kg,
        height_cm=height_cm,
        goal=goal,
    )


def create_log_row(activity_type: str, minutes: Number, logged_at: str) -> LogRow:
    return LogRow(type=activity_type, minutes=minutes, logged_at=logged_at)


def create_log_records(rows: list[dict[str, Any]]) -> list[LogRow]:
    return [
        create_log_row(row["type"], row["minutes"], row["logged_at"]) for row in rows
    ]


def create_activity_record(name: str, calories_per_60_min: Number) -> ActivityRecord:
    return ActivityRecord(name=name, calories_per_60_min=calories_per_60_min)


def create_activity_records(rows: list[dict[str, Any]]) -> list[ActivityRecord]:
    return [create_activity_record(row["name"], row[CAL_PER_HOUR]) for row in rows]


def create_notice_records(rows: list[dict[str, Any]]) -> list[NoticeRecord]:
    records: list[NoticeRecord] = []
    for row in rows:
        if row["event"] == "weekly_goal_reached":
            records.append(
                WeeklyGoalReached(
                    event=row["event"],
                    calories=row["calories"],
                    goal=row["goal"],
                    at=row["at"],
                )
            )
        else:
            records.append(
                ActivityLogged(
                    event=row["event"],
                    type=row["type"],
                    minutes=row["minutes"],
                    calories=row["calories"],
                    at=row["at"],
                )
            )
    return records


def create_user_records(user: dict[str, Any]) -> list[UserRecord]:
    return [
        UserRecord(
            age=user["age"],
            gender=Gender(user["gender"]),
            weight_kg=user["weight_kg"],
            height_cm=user["height_cm"],
            goal=user["goal"],
        )
    ]


def create_activity_logged(
    activity_type: str, minutes: Number, calories: int, at: str
) -> ActivityLogged:
    return ActivityLogged(
        event="activity_logged",
        type=activity_type,
        minutes=minutes,
        calories=calories,
        at=at,
    )


def create_weekly_goal_reached(calories: int, at: str) -> WeeklyGoalReached:
    return WeeklyGoalReached(
        event="weekly_goal_reached",
        calories=calories,
        goal=WEEKLY_GOAL,
        at=at,
    )


def create_log_response(
    log_row: LogRow, calories: int, weekly_calories: int
) -> LogResponse:
    return LogResponse(
        type=log_row.type,
        minutes=log_row.minutes,
        calories=calories,
        logged_at=log_row.logged_at,
        weekly_calories=weekly_calories,
        weekly_goal=WEEKLY_GOAL,
        goal_reached=weekly_calories >= WEEKLY_GOAL,
    )


def create_activity_response(record: ActivityRecord) -> ActivityResponse:
    return ActivityResponse(
        name=record.name, calories_per_60_min=record.calories_per_60_min
    )


def create_calories_log(log_row: LogRow, calories: int) -> CaloriesLog:
    return CaloriesLog(
        type=log_row.type,
        minutes=log_row.minutes,
        logged_at=log_row.logged_at,
        calories=calories,
    )


def create_calories_response(
    period: Period,
    window_from: str,
    to: str,
    total_calories: int,
    logs: list[CaloriesLog],
) -> CaloriesResponse:
    return CaloriesResponse(
        period=period,
        window_from=window_from,
        to=to,
        total_calories=total_calories,
        count=len(logs),
        logs=logs,
    )


def create_user_profile_response(user: UserRequest) -> UserProfileResponse:
    return UserProfileResponse(
        age=user.age,
        gender=user.gender,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        goal=user.goal,
    )


def create_targets_response(
    period: Period,
    calories_burned: int,
    weekly_calories: int,
    activity_level: str,
    activity: str,
    daily_targets: Optional[dict[str, Any]],
    bmr: Optional[Number],
    tdee: Optional[Number],
) -> TargetsResponse:
    return TargetsResponse(
        period=period,
        calories_burned=calories_burned,
        weekly_calories=weekly_calories,
        activity_level=activity_level,
        activity=activity,
        daily_targets=daily_targets,
        bmr=bmr,
        tdee=tdee,
    )


def create_request_stats_response(
    count: int, last_path: str, last_seconds: float
) -> RequestStatsResponse:
    return RequestStatsResponse(
        count=count, last_path=last_path, last_seconds=last_seconds
    )


def create_error(message: str) -> ErrorResponse:
    return ErrorResponse(error=message)


def create_macros_query(user: UserRecord, activity: str) -> MacrosQuery:
    return MacrosQuery(
        age=user.age,
        gender=user.gender.value,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        activity=activity,
        goal=user.goal,
    )
