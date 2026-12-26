"""pilcd: clock and weather on a Pico 2 W. Starts by itself at power-on."""
import sys
import time

import machine
import network
import ntptime

import store
import weather
from clock_page import UPDATING, ClockPage
from details_page import DetailsPage
from forecast_page import ForecastPage
from inputs import Inputs
from lcd import LCD
from settings_page import (NIGHT, NO_CHANGE, SCREEN_OFF, SettingsPage,
                           is_night, signal_text)

WEATHER_EVERY = 15 * 60  # seconds
WEATHER_STALE = 45 * 60
TIME_EVERY = 6 * 60 * 60
RETRY = 60
WIFI_RETRY = 45  # getting an address can take a while
AWAKE = 30  # how long a key lights the screen when it is off at night
SAVE_AFTER = 5  # wait for the last press, to spare the flash memory


class App:
    def __init__(self, secrets):
        self.secrets = secrets
        self.state = store.load()
        if "units" not in self.state:
            self.state["units"] = getattr(secrets, "UNITS", "C")
        self.lcd = LCD()
        clock = ClockPage()
        self.settings = SettingsPage(clock.small, self.state)
        self.pages = (clock, ForecastPage(clock.small, clock.icons),
                      DetailsPage(clock.small), self.settings)
        self.page = 0
        self.inputs = Inputs()
        self.icons = weather.load_icons()
        self.wlan = network.WLAN(network.STA_IF)

        self.screen_on = True
        self.lit = None  # brightness last sent to the screen
        self.awake_until = 0
        self.weather = None
        self.weather_error = None
        self.weather_at = 0
        self.refreshing = False  # A was pressed
        self.synced = False
        self.drawn = None
        # Times below are seconds since power-on, not clock time.
        self.next_wifi = self.next_time = self.next_weather = 0
        self.save_at = None
        self._ticks = time.ticks_ms()
        self._uptime_ms = 0

    def uptime(self):
        now = time.ticks_ms()
        self._uptime_ms += time.ticks_diff(now, self._ticks)
        self._ticks = now
        return self._uptime_ms // 1000

    def local_time(self):
        """None until the time is known."""
        if self.synced:
            return time.gmtime(time.time() + self.state["offset"])
        return None

    def dimmed(self):
        """Is it night, with a brightness of its own?"""
        now, s = self.local_time(), self.state
        return (now is not None and s["night"] != NO_CHANGE
                and is_night(now[3], s["night_from"], s["night_to"]))

    def level(self):
        """The brightness the screen should have now, 0 for off."""
        if not self.screen_on:
            return 0
        night = self.state["night"]
        if self.settings.editing == NIGHT and night != NO_CHANGE:
            return max(10, night)  # preview, but keep the page readable
        if self.settings.editing is None and self.dimmed():
            if night == SCREEN_OFF:
                return 10 if self.uptime() < self.awake_until else 0
            return night
        return self.state["brightness"]

    def light(self):
        level = self.level()
        if level != self.lit:
            self.lcd.backlight(level)
            self.lit = level

    def handle(self, key):
        dark = self.level() == 0
        self.awake_until = self.uptime() + AWAKE
        if dark:
            self.screen_on = True  # any key wakes the screen, and only that
            return
        if key == "B":
            self.screen_on = False
            self.settings.editing = None
        elif key == "A":
            self.next_weather = 0
            self.refreshing = True
        elif self.pages[self.page] is self.settings:
            changed = self.settings.handle(key)
            if changed:
                self.save_at = self.uptime() + SAVE_AFTER
            elif changed is None:
                self.turn_page(key)
        elif key == "press":
            self.page = 0
        elif key in ("left", "right"):
            self.turn_page(key)
        elif key in ("up", "down"):
            self.change_brightness(10 if key == "up" else -10)

    def turn_page(self, key):
        step = 1 if key == "right" else -1
        self.page = (self.page + step) % len(self.pages)

    def change_brightness(self, step):
        name = "brightness"
        if self.dimmed():
            if self.state["night"] == SCREEN_OFF:
                return  # only awake for a moment
            name = "night"
        self.state[name] = max(10, min(100, self.state[name] + step))
        self.save_at = self.uptime() + SAVE_AFTER

    def online(self):
        if self.wlan.isconnected():
            return True
        if self.uptime() >= self.next_wifi:
            self.next_wifi = self.uptime() + WIFI_RETRY
            try:
                # Start afresh each time. The Pico runs from USB: no power saving.
                self.wlan.active(False)
                self.wlan.active(True)
                self.wlan.config(pm=network.WLAN.PM_NONE)
                self.wlan.connect(self.secrets.WIFI_NAME,
                                  self.secrets.WIFI_PASSWORD)
            except OSError as e:
                print("Wi-Fi:", e)
        return False

    def sync_time(self):
        try:
            ntptime.timeout = 3
            ntptime.settime()  # the Pico's clock always holds UTC
            self.synced = True
            self.next_time = self.uptime() + TIME_EVERY
        except Exception as e:
            print("Time sync:", e)
            self.next_time = self.uptime() + RETRY

    def update_weather(self):
        self.refreshing = False
        s = self.secrets
        try:
            self.weather = weather.fetch(s.WEATHER_API_KEY, s.WEATHER_API_LAT,
                                         s.WEATHER_API_LON, self.icons)
            self.weather_at = self.uptime()
            self.weather_error = None
            self.next_weather = self.uptime() + WEATHER_EVERY
            if self.weather["offset"] != self.state["offset"]:
                self.state["offset"] = self.weather["offset"]
                self.save_at = self.uptime()
        except weather.KeyRejected:
            self.weather_error = "API key?"
            self.next_weather = self.uptime() + WEATHER_EVERY
        except Exception as e:
            print("Weather:", e)
            self.weather_error = "No weather"
            self.next_weather = self.uptime() + RETRY

    def draw(self, online):
        now = self.local_time()
        units = self.state["units"]
        stale = self.uptime() - self.weather_at > WEATHER_STALE
        status = self.weather_error
        if not online:
            status = "No Wi-Fi"
        elif self.refreshing:
            status = UPDATING
        view = (self.page, now and now[:5], self.weather_at, stale, status, units)
        if self.pages[self.page] is self.settings:
            rssi = self.wlan.status("rssi") if online else None
            self.settings.signal = signal_text(rssi)
            view = (self.page, self.settings.view())
        if view != self.drawn:
            self.pages[self.page].draw(self.lcd, now, self.weather,
                                       units, stale, status)
            self.lcd.show()
            self.drawn = view

    def step(self):
        key = self.inputs.get()
        while key:
            self.handle(key)
            key = self.inputs.get()
        online = self.online()
        self.draw(online)
        self.light()
        # One network job per round, so the screen updates in between.
        if online and self.uptime() >= self.next_time:
            self.sync_time()
        elif online and self.uptime() >= self.next_weather:
            self.update_weather()
        if self.save_at is not None and self.uptime() >= self.save_at:
            store.save(self.state)
            self.save_at = None

    def run(self):
        while True:
            self.step()
            time.sleep_ms(50)


def main():
    try:
        import secrets
    except ImportError:
        lcd = LCD()
        lcd.text("secrets.py is missing", 36, 64, 0xFFFF)
        lcd.show()
        lcd.backlight(70)
        return
    try:
        App(secrets).run()
    except Exception as e:
        sys.print_exception(e)
        time.sleep(10)  # time to read the error over USB, then start again
        machine.reset()


if __name__ == "__main__":
    main()
