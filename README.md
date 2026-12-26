# pilcd

A small clock and weather display: a Raspberry Pi Pico 2 W with a Waveshare
1.14" LCD, written in MicroPython. It is the successor of
[pipaper](https://github.com/olafrv/pipaper), which uses an e-paper screen.

![Clock page](docs/clock_day.png)

> Status: working on a real Pico 2 W. The case isn't designed yet.

## Parts

* [Raspberry Pi Pico 2 W](https://www.waveshare.com/wiki/Raspberry_Pi_Pico_2_W) with headers
* [Waveshare Pico-LCD-1.14](https://www.waveshare.com/wiki/Pico-LCD-1.14), the version with a joystick
* A micro-USB cable that carries data, and 2.4 GHz Wi-Fi
* A free [WeatherAPI](https://www.weatherapi.com/) key

## Setup

You need [uv](https://docs.astral.sh/uv/) on the PC. Run commands from this folder.

1. **Assemble.** With USB unplugged, press the LCD onto the Pico. The USB
   marking on the LCD must be at the Pico's USB end.
2. **Install MicroPython (once).** Download the latest `.uf2` from
   [micropython.org](https://micropython.org/download/RPI_PICO2_W/). Hold
   BOOTSEL while plugging in USB, then copy the file to the `RP2350` drive.
3. **Test the hardware.** Press everything once; each box turns green.

   ```
   uvx mpremote mount device run device/hwtest.py
   ```

4. **Add your details.** Copy `secrets.example.py` to `device/secrets.py` and
   fill it in. git ignores that file.
5. **Install the app.** Repeat this step after every change.

   ```
   uv run tools/deploy.py
   ```

## Controls

| Input | Action |
|---|---|
| Up / down | Brightness |
| Left / right | Change page: clock, forecast, details |
| Joystick press | Back to the clock |
| A | Refresh the weather |
| B | Screen off; any key turns it back on |

![Forecast page](docs/forecast.png)

The forecast shows each day's high and low, and the chance of rain or snow.

![Details page](docs/details.png)

## Good to know

* "No Wi-Fi" that won't go away: check the name and password, and whether the
  router must approve new devices (MAC filter).
* Weather updates every 15 minutes. Grey weather is over 45 minutes old.
* The time zone and daylight saving come from WeatherAPI for your coordinates.
* Requests use HTTPS, but MicroPython's `requests` doesn't verify the server's
  certificate.
* Anyone holding the Pico can read `secrets.py` from it over USB.

## Development

* `device/`: everything that is copied to the Pico. Pins are in `board.py`.
* `tools/build_assets.py`: turns the fonts and emoji into bitmaps
  (`uv run tools/build_assets.py`).
* `tests/`: runs the app on real MicroPython with simulated hardware, and
  redraws the pictures in `docs/` (`cd tests`, `npm install`, `npm test`).

## Licenses

The code is under the [MIT License](LICENSE). The bitmaps in `device/*.bin` are
made from DejaVu Sans and Noto Emoji; see `tools/fonts/` for their licenses.
`tools/conditions.json` is WeatherAPI's
[condition list](https://www.weatherapi.com/docs/weather_conditions.json) with
emoji added.
