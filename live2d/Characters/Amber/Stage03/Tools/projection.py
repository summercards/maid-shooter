"""Reference coordinate system for the localized contact fields."""

from pathlib import Path
import numpy as np

P = Path(__file__).resolve().parents[1]


def fade(y, a, b):
    t = np.clip((y - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
