"""Pin map of the Waveshare Pico-LCD-1.14 (the version with a joystick)."""

LCD_DC = 8
LCD_CS = 9
LCD_CLK = 10
LCD_DIN = 11
LCD_RST = 12
LCD_BL = 13

# Inputs connect the pin to ground when pressed.
# All seven were confirmed on a real board with hwtest.py.
INPUTS = {
    "A": 15,
    "B": 17,
    "up": 2,
    "press": 3,
    "left": 16,
    "down": 18,
    "right": 20,
}
