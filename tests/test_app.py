import gc
import json
import time

from fakes import PWM, WLAN, Ntp, Pin, Web

import board
import hwtest
import store
import weather
from clock_page import date_text
from main import WIFI_RETRY, App


def reply(code=1003, text="Partly cloudy", is_day=1, local="2026-07-01 9:05",
          epoch=1782889532, temp=21.4):
    return {"location": {"localtime": local, "localtime_epoch": epoch},
            "current": {"temp_c": temp, "temp_f": 70.5, "is_day": is_day,
                        "condition": {"code": code, "text": text}}}


def save(app, name):
    with open(name + ".raw", "wb") as f:
        f.write(app.lcd.buffer)


def press(name):
    pin = Pin.all[board.INPUTS[name]]
    time.sleep_ms(45)
    for level in (0, 1, 0):  # contacts bounce
        pin.edge(level)
    time.sleep_ms(45)
    for level in (1, 0, 1):
        pin.edge(level)


# --- Dates and time zones
def day(d):
    return date_text((2026, 12, d, 0, 0, 0, 5, 0))


assert day(26) == "Sat, Dec 26th"
assert [day(d)[-2:] for d in (1, 2, 3, 4, 11, 12, 13, 21, 22, 23, 31)] == [
    "st", "nd", "rd", "th", "th", "th", "th", "st", "nd", "rd", "st"]

for text, offset in (("2026-07-01 9:05", 7200), ("2026-07-01 12:35", 19800),
                     ("2026-07-01 12:50", 20700), ("2026-07-01 2:05", -18000),
                     ("2026-06-30 23:05", -28800), ("2026-07-01 7:05", 0)):
    for seconds in (0, 59):
        got = weather.utc_offset({
            "localtime": text,
            "localtime_epoch": time.mktime((2026, 7, 1, 7, 5, seconds, 0, 0))})
        assert got == offset, (text, seconds, got)

# --- Every known condition has a drawable icon
icons = weather.load_icons()
assert len(icons) == 48, len(icons)


class Secrets:
    WIFI_NAME = WIFI_PASSWORD = "x"
    WEATHER_API_KEY, WEATHER_API_LAT, WEATHER_API_LON = "k", "1", "2"


app = App(Secrets)
app.light()
for pair in icons.values():
    for code in pair:
        assert code in app.page.icons._glyphs, hex(code)

# --- No Wi-Fi: still draws, and waits before trying again
app.step()
app.step()
assert WLAN.attempts == 1 and app.drawn[3] == "No Wi-Fi"
app._uptime_ms += (WIFI_RETRY + 1) * 1000
app.step()
assert WLAN.attempts == 2

# --- The first weather request fails: the clock carries on (pipaper crashed)
WLAN.connected = True
Ntp.fail = True
app.step()
assert not app.synced
Ntp.fail = False
app._uptime_ms += 61000
app.step()
assert app.synced
app.step()
app.step()
assert app.weather is None and app.drawn[3] == "No weather"
save(app, "test_no_weather")

# --- Weather arrives
Web.data = reply()
app._uptime_ms += 61000
app.step()
app.step()
assert app.weather["C"] == 21.4 and app.state["offset"] == 7200
assert app.drawn[3] is None and Web.url.startswith("https://")
app.step()
assert store.load()["offset"] == 7200
calls = Web.calls
app.step()
assert Web.calls == calls, "must wait 15 minutes"

# --- Keys: one press per push despite bouncing
level = app.state["brightness"]
press("up")
app.step()
assert app.state["brightness"] == level + 10
press("B")
app.step()
assert PWM.duty == 0
press("down")  # only wakes the screen
app.step()
assert PWM.duty > 0 and app.state["brightness"] == level + 10
for _ in range(15):
    press("down")
    app.step()
assert app.state["brightness"] == 10 and PWM.duty > 0
app._uptime_ms += 6000
app.step()
assert store.load()["brightness"] == 10
press("A")
app.step()
assert Web.calls == calls + 1

# --- Old weather turns grey, a bad key is reported
Web.data = None
app._uptime_ms += 46 * 60 * 1000
app.sync_time()
app.step()
app.step()
assert app.drawn[2] and app.drawn[3] == "No weather"
Web.data, Web.status = {}, 403
app._uptime_ms += 61000
app.step()
app.step()
assert app.drawn[3] == "API key?"
Web.status = 200

# --- A damaged settings file is ignored
with open("state.json", "w") as f:
    f.write('{"brigh')
assert store.load() == store.DEFAULTS


# --- Pictures for the README
def picture(name, now, data, stale=False, status=None):
    app.page.draw(app.lcd, now, data and weather.parse(data, icons), "C",
                  stale, status)
    save(app, name)


NOW = (2026, 12, 26, 13, 4, 0, 5, 360)
picture("clock_day", NOW, reply(1000, "Sunny"))
picture("test_long", (2026, 9, 30, 20, 48, 0, 2, 0),
        reply(1276, "Moderate or heavy rain with thunder", 0, temp=-12.6),
        True, "No Wi-Fi")
picture("clock_rain", NOW, reply(1183, "Light rain", temp=6.2))


class Names:
    pass


seen = {board.INPUTS[n] for n in ("up", "A", "press")}
hwtest.draw(app.lcd, [board.INPUTS["press"], 7], seen,
            {v: k for k, v in board.INPUTS.items()})
save(app, "hwtest")

gc.collect()
print("All tests passed. RAM used:", gc.mem_alloc() // 1024, "KB")
