"""Small settings that survive a power cut, kept in state.json."""
import json

PATH = "state.json"
DEFAULTS = {"brightness": 70, "offset": 0}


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
