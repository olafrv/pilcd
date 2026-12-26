"""The settings page. Up/down choose a row, pressing the joystick starts and
ends a change. The values live in the state that store.py saves."""
from gfx import BLACK, GREEN, GREY, RED, WHITE, YELLOW, rgb

NO_CHANGE = -1  # values of "night", besides a brightness of 10 to 100
SCREEN_OFF = 0

BRIGHTNESS, NIGHT, NIGHT_FROM, NIGHT_TO, UNITS = range(5)
LABELS = ("Brightness", "At night", "Night starts", "Night ends", "Units")
ROW_HEIGHT = 22


def is_night(hour, start, end):
    if start <= end:
        return start <= hour < end
    return hour >= start or hour < end


def signal_text(rssi):
    """rssi is in dBm, or None without a connection."""
    if rssi is None:
        return "Not connected"
    return "Strong" if rssi > -60 else "OK" if rssi > -75 else "Weak"


class SettingsPage:
    def __init__(self, small, state):
        self.small = small
        self.state = state
        self.row = 0
        self.editing = None  # the row being changed
        self.signal = ""

    def view(self):
        """Everything shown here; the page is redrawn when it changes."""
        return (self.row, self.editing, self.signal,
                [self._value(i) for i in range(len(LABELS))])

    def handle(self, key):
        """None: key not used here. True: a setting changed. False: neither."""
        if key == "press":
            self.editing = self.row if self.editing is None else None
        elif self.editing is not None:
            if key in ("up", "right"):
                self._change(1)
                return True
            if key in ("down", "left"):
                self._change(-1)
                return True
            return None
        elif key == "up":
            self.row = (self.row - 1) % len(LABELS)
        elif key == "down":
            self.row = (self.row + 1) % len(LABELS)
        else:
            return None
        return False

    def _change(self, step):
        s = self.state
        if self.editing == BRIGHTNESS:
            s["brightness"] = max(10, min(100, s["brightness"] + step * 10))
        elif self.editing == NIGHT:
            # No change, screen off, 10%, 20% ... 100%
            place = -1 if s["night"] == NO_CHANGE else s["night"] // 10
            place = max(-1, min(10, place + step))
            s["night"] = NO_CHANGE if place < 0 else place * 10
        elif self.editing == NIGHT_FROM:
            s["night_from"] = (s["night_from"] + step) % 24
        elif self.editing == NIGHT_TO:
            s["night_to"] = (s["night_to"] + step) % 24
        elif self.editing == UNITS:
            s["units"] = "F" if s["units"] == "C" else "C"

    def _value(self, row):
        s = self.state
        if row == BRIGHTNESS:
            return "{}%".format(s["brightness"])
        if row == NIGHT:
            return {NO_CHANGE: "No change", SCREEN_OFF: "Screen off"}.get(
                s["night"], "{}%".format(s["night"]))
        if row == UNITS:
            return "°" + s["units"]
        return "{:02d}:00".format(
            s["night_from" if row == NIGHT_FROM else "night_to"])

    def draw(self, lcd, now, weather, units, stale, status):
        lcd.fill(rgb(*BLACK))
        for i, label in enumerate(LABELS):
            color = WHITE if i == self.row else GREY
            value = self._value(i)
            if i == self.editing:
                color = YELLOW
                value = "< " + value + " >"
            self._row(lcd, i, label, value, color, color)
            if i == self.row:
                self.small.draw(lcd, ">", 4, 2 + i * ROW_HEIGHT, color)
        self._row(lcd, len(LABELS), "Wi-Fi signal", self.signal, GREY,
                  RED if self.signal == signal_text(None) else GREEN)

    def _row(self, lcd, row, label, value, label_color, value_color):
        y = 2 + row * ROW_HEIGHT
        self.small.draw(lcd, label, 20, y, label_color)
        self.small.draw(lcd, value, 234 - self.small.width(value), y,
                        value_color)
