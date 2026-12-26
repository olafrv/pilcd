"""The clock and weather page."""
from gfx import BLACK, BLUE, GREY, RED, WHITE, YELLOW, Glyphs, rgb

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
ICON_COLORS = {0x2600: YELLOW, 0x1F319: YELLOW, 0x26C5: YELLOW,
               0x1F325: YELLOW, 0x2601: GREY, 0x1F32B: GREY,
               0x2744: WHITE, 0x1F328: WHITE, 0x2753: GREY}
UPDATING = "Updating..."


def status_color(status):
    return BLUE if status == UPDATING else RED


def date_text(now):
    """now is a time.localtime() tuple. Example: "Sat, Dec 26th"."""
    day = now[2]
    suffix = "th"
    if not 11 <= day <= 13:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
    return "{}, {} {}{}".format(DAYS[now[6]], MONTHS[now[1] - 1], day, suffix)


class ClockPage:
    def __init__(self):
        self.clock = Glyphs("clock.bin")
        self.medium = Glyphs("medium.bin")
        self.small = Glyphs("small.bin")
        self.icons = Glyphs("icons.bin")

    def draw(self, lcd, now, weather, units, stale, status):
        """now: local time tuple, or None before the first time sync."""
        lcd.fill(rgb(*BLACK))
        if now:
            self.small.draw(lcd, date_text(now), 8, 6, GREY)
            text = "{:02d}:{:02d}".format(now[3], now[4])
        else:
            text = "--:--"
        if status:
            self.small.draw(lcd, status, 232 - self.small.width(status), 6,
                            status_color(status))
        x = 234 - self.clock.width(text)
        self.clock.draw(lcd, text, x, 60 - self.clock.height // 2, WHITE)

        icon = weather["icon"] if weather else 0x2753
        color = GREY if stale else ICON_COLORS.get(icon, BLUE)
        self.icons.draw(lcd, chr(icon), 6, 28, color)
        if weather:
            color = GREY if stale else WHITE
            temp = "{}°{}".format(round(weather[units]), units)
            end = self.medium.draw(lcd, temp, 8, 104, color)
            text = self.small.fit(weather["text"], 232 - end - 12)
            self.small.draw(lcd, text, end + 12, 108, GREY)
