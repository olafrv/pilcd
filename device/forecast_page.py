"""The forecast page: today and the next two days, side by side."""
from clock_page import DAYS, ICON_COLORS, status_color
from gfx import BLACK, BLUE, GREY, WHITE, rgb

COLUMN = 80


class ForecastPage:
    def __init__(self, small, icons):
        self.small = small
        self.icons = icons

    def _centre(self, lcd, text, middle, y, color):
        self.small.draw(lcd, text, middle - self.small.width(text) // 2, y,
                        color)

    def draw(self, lcd, now, weather, units, stale, status):
        lcd.fill(rgb(*BLACK))
        if weather:
            for i, day in enumerate(weather["days"]):
                self._day(lcd, i * COLUMN, day, now, units, stale)
        else:
            self._centre(lcd, "No forecast yet", 120, 60, GREY)
        if status:  # takes the place of the rain row
            lcd.fill_rect(0, 110, 240, 25, rgb(*BLACK))
            self._centre(lcd, status, 120, 113, status_color(status))

    def _day(self, lcd, x, day, now, units, stale):
        middle = x + COLUMN // 2
        today = now and tuple(now[:3]) == day["date"]
        self._centre(lcd, "Today" if today else DAYS[day["weekday"]], middle, 5,
                     WHITE if today else GREY)
        color = GREY if stale else ICON_COLORS.get(day["icon"], BLUE)
        self.icons.draw(lcd, chr(day["icon"]), middle - 32, 24, color)
        low, high = day[units]
        high, low = "{}°".format(round(high)), " {}°".format(round(low))
        width = self.small.width(high + low)
        end = self.small.draw(lcd, high, middle - width // 2, 91,
                              GREY if stale else WHITE)
        self.small.draw(lcd, low, end, 91, GREY)
        self._centre(lcd, "{}%".format(day["rain"]), middle, 113,
                     GREY if stale else BLUE)
