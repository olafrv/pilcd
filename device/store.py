"""Small settings that survive a power cut, kept in state.json."""
import json

PATH = "state.json"
DEFAULTS = {
    "brightness": 70,
    "offset": 0,       # seconds between local time and UTC
    "night": -1,       # brightness at night, 0: screen off, -1: no change
    "night_from": 22,  # hours
    "night_to": 7,
}


def load():
    state = dict(DEFAULTS)
    try:
        with open(PATH) as f:
            state.update(json.load(f))
    except (OSError, ValueError):
        pass  # first start, or a half-written file
    return state


def save(state):
    with open(PATH, "w") as f:
        json.dump(state, f)
