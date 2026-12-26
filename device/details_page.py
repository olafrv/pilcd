"""The details page: six readings in two columns."""
from clock_page import status_color
from gfx import BLACK, GREY, WHITE, Glyphs, rgb


def rain_text(details, units):
    amount = details["rain"][units]
    if units == "F":
        return "{:.2f} in".format(amount)
    return ("{:.1f} mm" if amount < 9.95 else "{:.0f} mm").format(amount)


class DetailsPage:
    def __init__(self, small):
        self.small = small
        self.value = Glyphs("value.bin")

    def draw(self, lcd, now, weather, units, stale, status):
        lcd.fill(rgb(*BLACK))
        if weather:
            d = weather["details"]
            metric = units == "C"
            wind = "{} {}".format(round(d["wind"][units]),
                                  "km/h" if metric else "mph")
            cells = [("Feels like",
                      "{}°{}".format(round(d["feels"][units]), units)),
                     ("Humidity", "{}%".format(d["humidity"])),
                     ("Wind " + d["wind_dir"], wind),
                     ("Rain today", rain_text(d, units)),
                     ("Sunrise", d["sunrise"]),
                     ("Sunset", d["sunset"])]
            if status:
                cells = cells[:4]  # the message takes the last row
            for i, (label, value) in enumerate(cells):
                x, y = 10 + i % 2 * 120, 3 + i // 2 * 45
                self.small.draw(lcd, label, x, y, GREY)
                self.value.draw(lcd, value, x, y + 18,
                                GREY if stale else WHITE)
        else:
            self._centre(lcd, "No details yet", 60, GREY)
        if status:
            self._centre(lcd, status, 107, status_color(status))

    def _centre(self, lcd, text, y, color):
        self.small.draw(lcd, text, 120 - self.small.width(text) // 2, y, color)
