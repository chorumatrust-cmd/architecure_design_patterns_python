import json
import urllib.parse
import urllib.request
from dataclasses import asdict
from datetime import datetime, timedelta

from flask import Flask, jsonify, request

from decorators.request_log import request_log
from factories.records import (
    burned_calories,
    create_activity_logged,
    create_activity_record,
    create_activity_records,
    create_activity_request,
    create_activity_response,
    create_calories_log,
    create_calories_response,
    create_error,
    create_log_records,
    create_log_request,
    create_log_response,
    create_log_row,
    create_macros_query,
    create_notice_records,
    create_period_request,
    create_request_stats_response,
    create_targets_response,
    create_user_profile_response,
    create_user_records,
    create_user_request,
    create_weekly_goal_reached,
)
from models.const import (
    ACTIVITY_FOR_API,
    CAL_PER_HOUR,
    LIFESTYLE_ACTIVITY,
    MIN_CAL_PER_WEEK,
    WEEKLY_GOAL,
)
from models.enums import ActivityLevel, Gender, Period
from singleton.requests import Requests

app = Flask(__name__)


def _error_response(message, status=400):
    return jsonify(asdict(create_error(message))), status


def _model_response(product, status=200):
    return jsonify(asdict(product)), status


@app.route("/log", methods=["POST"])
@request_log
def log_activity():
    print("got a log request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return _error_response("body must be a json object")

    activity_type = body.get("type")
    minutes = body.get("minutes")
    if activity_type is None or minutes is None:
        return _error_response("type and minutes are required")

    try:
        minutes = float(minutes)
    except (TypeError, ValueError):
        return _error_response("minutes must be a number")

    if minutes <= 0:
        return _error_response("minutes must be greater than 0")

    if minutes == int(minutes):
        minutes = int(minutes)

    incoming = create_log_request(activity_type, minutes)

    activities_file = open("data/activities.json", "r")
    activity_records = create_activity_records(json.loads(activities_file.read()))
    activities_file.close()

    activity = next(
        (row for row in activity_records if row.name == incoming.type), None
    )
    if activity is None:
        return _error_response("unknown activity")

    calories = burned_calories(activity.calories_per_60_min, incoming.minutes)

    try:
        logs_file = open("data/logs.json", "r")
        logs = create_log_records(json.loads(logs_file.read()))
        logs_file.close()
    except Exception as err:
        print("could not read logs", err)
        logs = []

    now = datetime.now()
    entry = create_log_row(
        incoming.type,
        incoming.minutes,
        now.strftime("%Y-%m-%dT%H:%M:%S"),
    )
    logs.append(entry)

    out = open("data/logs.json", "w")
    out.write(json.dumps([asdict(row) for row in logs], indent=2))
    out.close()

    print("saved", asdict(entry), "burned", calories)

    week_start = now - timedelta(days=7)
    week_total = 0
    for item in logs:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < week_start or when > now:
            continue
        matched_activity = next(
            (row for row in activity_records if row.name == item.type), None
        )
        if matched_activity is None:
            continue
        week_total += burned_calories(
            matched_activity.calories_per_60_min, float(item.minutes)
        )

    try:
        notices_file = open("data/notices.json", "r")
        notices = create_notice_records(json.loads(notices_file.read()))
        notices_file.close()
    except Exception as err:
        print("could not read notices", err)
        notices = []

    notices.append(
        create_activity_logged(entry.type, entry.minutes, calories, entry.logged_at)
    )
    if week_total >= WEEKLY_GOAL:
        notices.append(create_weekly_goal_reached(week_total, entry.logged_at))
        print("weekly goal reached", week_total)

    notices_out = open("data/notices.json", "w")
    notices_out.write(json.dumps([asdict(row) for row in notices], indent=2))
    notices_out.close()

    return _model_response(create_log_response(entry, calories, week_total), 201)


@app.route("/log/undo", methods=["POST"])
@request_log
def undo_log():
    print("undo last log")
    try:
        logs_file = open("data/logs.json", "r")
        logs = create_log_records(json.loads(logs_file.read()))
        logs_file.close()
    except Exception as err:
        print("could not read logs", err)
        logs = []
    if len(logs) == 0:
        return _error_response("nothing to undo")
    removed = logs.pop()
    out = open("data/logs.json", "w")
    out.write(json.dumps([asdict(row) for row in logs], indent=2))
    out.close()
    print("undid", asdict(removed))
    return _model_response(removed)


@app.route("/notices", methods=["GET"])
@request_log
def list_notices():
    print("got a notices request")
    try:
        notices_file = open("data/notices.json", "r")
        notices = create_notice_records(json.loads(notices_file.read()))
        notices_file.close()
    except Exception as err:
        print("could not read notices", err)
        notices = []
    return jsonify([asdict(row) for row in notices])


@app.route("/stats", methods=["GET"])
@request_log
def stats():
    print("got a stats request")
    requests = Requests.get_instance()
    response = create_request_stats_response(
        requests.count, requests.last_path, requests.last_seconds
    )
    return _model_response(response)


@app.route("/activities", methods=["GET"])
@request_log
def list_activities():
    print("got an activities list request")
    activities_file = open("data/activities.json", "r")
    activities = create_activity_records(json.loads(activities_file.read()))
    activities_file.close()
    responses = [create_activity_response(row) for row in activities]
    return jsonify([asdict(row) for row in responses])


@app.route("/activities", methods=["POST"])
@request_log
def add_activity():
    print("got an add activity request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return _error_response("body must be a json object")

    name = body.get("name")
    calories_per_60_min = body.get(CAL_PER_HOUR)
    if name is None or calories_per_60_min is None:
        return _error_response("name and calories_per_60_min are required")

    if not isinstance(name, str) or name.strip() == "":
        return _error_response("name must be a non-empty string")

    name = name.strip()

    try:
        calories_per_60_min = float(calories_per_60_min)
    except (TypeError, ValueError):
        return _error_response("calories_per_60_min must be a number")

    if calories_per_60_min <= 0:
        return _error_response("calories_per_60_min must be greater than 0")

    if calories_per_60_min == int(calories_per_60_min):
        calories_per_60_min = int(calories_per_60_min)

    incoming = create_activity_request(name, calories_per_60_min)

    activities_file = open("data/activities.json", "r")
    activities = create_activity_records(json.loads(activities_file.read()))
    activities_file.close()

    if any(row.name == incoming.name for row in activities):
        return _error_response("activity already exists")

    entry = create_activity_record(incoming.name, incoming.calories_per_60_min)
    activities.append(entry)

    out = open("data/activities.json", "w")
    out.write(json.dumps([asdict(row) for row in activities], indent=2))
    out.close()

    print("saved activity", asdict(entry))
    return _model_response(create_activity_response(entry), 201)


@app.route("/calories", methods=["GET"])
@request_log
def calories():
    print("got a calories request", request.args)
    try:
        incoming = create_period_request(request.args.get("period"))
    except (TypeError, ValueError):
        return _error_response("period must be day, week or month")

    now = datetime.now()
    if incoming.period == Period.DAY:
        start = now - timedelta(days=1)
    elif incoming.period == Period.WEEK:
        start = now - timedelta(days=7)
    else:
        start = now - timedelta(days=30)

    try:
        logs_file = open("data/logs.json", "r")
        logs = create_log_records(json.loads(logs_file.read()))
        logs_file.close()
    except Exception as err:
        print("could not read logs", err)
        logs = []

    activities_file = open("data/activities.json", "r")
    activities = create_activity_records(json.loads(activities_file.read()))
    activities_file.close()

    total = 0
    matched = []
    for item in logs:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < start or when > now:
            continue

        activity = next((row for row in activities if row.name == item.type), None)
        if activity is None:
            print("skipping unknown activity", item.type)
            continue

        burned = burned_calories(activity.calories_per_60_min, float(item.minutes))
        total += burned
        matched.append(create_calories_log(item, burned))

    response = create_calories_response(
        incoming.period,
        start.strftime("%Y-%m-%dT%H:%M:%S"),
        now.strftime("%Y-%m-%dT%H:%M:%S"),
        total,
        matched,
    )
    return jsonify(response.to_dict())


@app.route("/user", methods=["POST"])
@request_log
def save_user():
    print("got a save user request", request.args)
    age = request.args.get("age")
    gender = request.args.get("gender")
    weight_kg = request.args.get("weight_kg")
    height_cm = request.args.get("height_cm")
    goal = request.args.get("goal")

    if (
        age is None
        or gender is None
        or weight_kg is None
        or height_cm is None
        or goal is None
    ):
        return _error_response(
            "age, gender, weight_kg, height_cm and goal are required"
        )

    try:
        age = float(age)
        weight_kg = float(weight_kg)
        height_cm = float(height_cm)
    except (TypeError, ValueError):
        return _error_response("age, weight_kg and height_cm must be numbers")

    if age <= 0 or weight_kg <= 0 or height_cm <= 0:
        return _error_response("age, weight_kg and height_cm must be greater than 0")

    if age == int(age):
        age = int(age)
    if weight_kg == int(weight_kg):
        weight_kg = int(weight_kg)
    if height_cm == int(height_cm):
        height_cm = int(height_cm)

    gender = gender.strip().lower()
    if gender not in (Gender.MALE.value, Gender.FEMALE.value):
        return _error_response("gender must be male or female")

    goal = goal.strip().lower()
    if goal not in ("lose", "maintain", "gain"):
        return _error_response("goal must be lose, maintain or gain")

    incoming = create_user_request(age, gender, weight_kg, height_cm, goal)
    user_record = create_user_records(asdict(incoming))[0]

    out = open("data/user.json", "w")
    out.write(json.dumps(asdict(user_record), indent=2))
    out.close()

    print("saved user", asdict(user_record))
    return _model_response(create_user_profile_response(incoming))


@app.route("/targets", methods=["GET"])
@request_log
def daily_targets():
    print("got a targets request", request.args)
    try:
        incoming = create_period_request(request.args.get("period"))
    except (TypeError, ValueError):
        return _error_response("period must be day, week or month")

    now = datetime.now()
    if incoming.period == Period.DAY:
        start = now - timedelta(days=1)
    elif incoming.period == Period.WEEK:
        start = now - timedelta(days=7)
    else:
        start = now - timedelta(days=30)

    try:
        user_file = open("data/user.json", "r")
        user_data = json.loads(user_file.read())
        user_file.close()
    except Exception as err:
        print("could not read user", err)
        return _error_response("user is not saved")

    if (
        "age" not in user_data
        or "gender" not in user_data
        or "weight_kg" not in user_data
        or "height_cm" not in user_data
        or "goal" not in user_data
    ):
        return _error_response("saved user is missing details")

    if user_data["gender"] not in (Gender.MALE.value, Gender.FEMALE.value):
        return _error_response("saved user gender is not supported")

    user = create_user_records(user_data)[0]

    try:
        logs_file = open("data/logs.json", "r")
        logs = create_log_records(json.loads(logs_file.read()))
        logs_file.close()
    except Exception as err:
        print("could not read logs", err)
        logs = []

    activities_file = open("data/activities.json", "r")
    activities = create_activity_records(json.loads(activities_file.read()))
    activities_file.close()

    total = 0
    for item in logs:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < start or when > now:
            continue

        activity = next((row for row in activities if row.name == item.type), None)
        if activity is None:
            print("skipping unknown activity", item.type)
            continue

        total += burned_calories(activity.calories_per_60_min, float(item.minutes))

    if incoming.period == Period.DAY:
        weekly_calories = total * 7
    elif incoming.period == Period.WEEK:
        weekly_calories = total
    else:
        weekly_calories = int(round(total * 7 / 30))

    activity_level = ActivityLevel.NOT_ACTIVE
    for level in ActivityLevel:
        band = LIFESTYLE_ACTIVITY[level][user.gender]
        if weekly_calories >= band[MIN_CAL_PER_WEEK]:
            activity_level = level

    api_activity = ACTIVITY_FOR_API[activity_level]
    macros_query = create_macros_query(user, api_activity)
    query = urllib.parse.urlencode(asdict(macros_query))
    url = "https://calorieapiadmin.com/api/v1/public/calc/macros?" + query
    print("calling", url)

    try:
        outgoing = urllib.request.Request(
            url, headers={"User-Agent": "calorie-lab/1.0"}
        )
        remote = urllib.request.urlopen(outgoing, timeout=10)
        payload = json.loads(remote.read().decode())
        remote.close()
    except Exception as err:
        print("macros api failed", err)
        return _error_response("could not load daily targets", 502)

    response = create_targets_response(
        incoming.period,
        total,
        weekly_calories,
        activity_level.value.replace("_", " "),
        api_activity,
        payload.get("daily_targets"),
        payload.get("bmr"),
        payload.get("tdee"),
    )
    return _model_response(response)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
