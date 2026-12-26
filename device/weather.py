"""Current weather from https://www.weatherapi.com/"""
import json
import time

import requests

URL = "https://api.weatherapi.com/v1/current.json?key={}&q={},{}"
QUESTION_MARK = 0x2753


class KeyRejected(Exception):
    pass


def utc_offset(location):
    """Seconds between local time and UTC, daylight saving included."""
    date, clock = location["localtime"].split(" ")
    year, month, day = [int(v) for v in date.split("-")]
    hour, minute = [int(v) for v in clock.split(":")]
    local = time.mktime((year, month, day, hour, minute, 0, 0, 0))
    diff = local - location["localtime_epoch"]
    # Real offsets are multiples of 15 minutes; localtime has no seconds.
    return (diff + 450) // 900 * 900


def parse(data, icons):
    now = data["current"]
    pair = icons.get(str(now["condition"]["code"]))
    is_day = bool(now["is_day"])
    return {
        "text": now["condition"]["text"].strip(),
        "icon": pair[0 if is_day else 1] if pair else QUESTION_MARK,
        "C": now["temp_c"],
        "F": now["temp_f"],
        "offset": utc_offset(data["location"]),
    }


def load_icons(path="conditions.json"):
    with open(path) as f:
        return json.load(f)


def fetch(key, lat, lon, icons):
    response = requests.get(URL.format(key, lat, lon), timeout=10)
    try:
        if response.status_code in (401, 403):
            raise KeyRejected()
        if response.status_code != 200:
            raise OSError("weather HTTP {}".format(response.status_code))
        return parse(response.json(), icons)
    finally:
        response.close()
