"""Current weather and forecast from https://www.weatherapi.com/"""
import json
import time

import requests

# hour=12 leaves out the other 23 hours of each day: 5 KB instead of 53 KB.
URL = ("https://api.weatherapi.com/v1/forecast.json?key={}&q={},{}"
       "&days=3&hour=12&aqi=no&alerts=no")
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


def clock_24h(text):
    """"08:05 PM" -> "20:05". Near the poles there may be no sunrise."""
    try:
        clock, half = text.split(" ")
        hour, minute = [int(v) for v in clock.split(":")]
    except ValueError:
        return "--:--"
    return "{:02d}:{:02d}".format(hour % 12 + (12 if half == "PM" else 0),
                                  minute)


def parse_details(now, today):
    return {
        "feels": {"C": now["feelslike_c"], "F": now["feelslike_f"]},
        "humidity": now["humidity"],
        "wind": {"C": now["wind_kph"], "F": now["wind_mph"]},
        "wind_dir": now["wind_dir"],
        "rain": {"C": today["day"]["totalprecip_mm"],
                 "F": today["day"]["totalprecip_in"]},
        "sunrise": clock_24h(today["astro"]["sunrise"]),
        "sunset": clock_24h(today["astro"]["sunset"]),
    }


def parse_day(data, icons):
    date = tuple([int(v) for v in data["date"].split("-")])
    day = data["day"]
    pair = icons.get(str(day["condition"]["code"]))
    return {
        "date": date,
        "weekday": time.gmtime(time.mktime(date + (12, 0, 0, 0, 0)))[6],
        "icon": pair[0] if pair else QUESTION_MARK,
        "C": (day["mintemp_c"], day["maxtemp_c"]),
        "F": (day["mintemp_f"], day["maxtemp_f"]),
        "rain": max(day["daily_chance_of_rain"], day["daily_chance_of_snow"]),
    }


def parse(data, icons):
    now = data["current"]
    days = data["forecast"]["forecastday"][:3]
    pair = icons.get(str(now["condition"]["code"]))
    is_day = bool(now["is_day"])
    return {
        "text": now["condition"]["text"].strip(),
        "icon": pair[0 if is_day else 1] if pair else QUESTION_MARK,
        "C": now["temp_c"],
        "F": now["temp_f"],
        "offset": utc_offset(data["location"]),
        "days": [parse_day(d, icons) for d in days],
        "details": parse_details(now, days[0]),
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
