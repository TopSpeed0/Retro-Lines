"""The seven tetrominoes, their rotations, and the bag they come out of."""

from __future__ import annotations

import random

# Each piece lives in a square box and rotates inside it. Cells are (x, y) from the top-left.
BASE = {
    "I": (4, [(0, 1), (1, 1), (2, 1), (3, 1)]),
    "O": (4, [(1, 1), (2, 1), (1, 2), (2, 2)]),
    "T": (3, [(1, 0), (0, 1), (1, 1), (2, 1)]),
    "S": (3, [(1, 0), (2, 0), (0, 1), (1, 1)]),
    "Z": (3, [(0, 0), (1, 0), (1, 1), (2, 1)]),
    "J": (3, [(0, 0), (0, 1), (1, 1), (2, 1)]),
    "L": (3, [(2, 0), (0, 1), (1, 1), (2, 1)]),
}

ORDER = list(BASE)
COLOR_OF = {name: index + 1 for index, name in enumerate(ORDER)}

# Rotation nudges, tried in order. Not full SRS, but enough that spinning against a
# wall or a stack does what your hands expect instead of silently refusing.
KICKS = [(0, 0), (-1, 0), (1, 0), (-2, 0), (2, 0), (0, -1), (-1, -1), (1, -1)]


def _rotate(cells: list[tuple[int, int]], size: int) -> list[tuple[int, int]]:
    """One quarter turn clockwise inside the box."""
    return [(size - 1 - y, x) for x, y in cells]


def _states(name: str) -> list[list[tuple[int, int]]]:
    size, cells = BASE[name]
    out = [sorted(cells)]
    for _ in range(3):
        cells = _rotate(cells, size)
        out.append(sorted(cells))
    return out


STATES = {name: _states(name) for name in BASE}


class Bag:
    """The 7-bag randomiser: every piece shows up once per bag, so no long droughts."""

    def __init__(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self._queue: list[str] = []

    def _refill(self) -> None:
        batch = ORDER[:]
        self._rng.shuffle(batch)
        self._queue.extend(batch)

    def peek(self, count: int = 1) -> list[str]:
        while len(self._queue) < count:
            self._refill()
        return self._queue[:count]

    def take(self) -> str:
        self.peek(1)
        return self._queue.pop(0)


class Piece:
    __slots__ = ("name", "rotation", "x", "y")

    def __init__(self, name: str, x: int = 3, y: int = -1) -> None:
        self.name = name
        self.rotation = 0
        self.x = x
        self.y = y

    @property
    def color(self) -> int:
        return COLOR_OF[self.name]

    def cells(self, rotation: int | None = None, x: int | None = None, y: int | None = None):
        rotation = self.rotation if rotation is None else rotation
        x = self.x if x is None else x
        y = self.y if y is None else y
        for cx, cy in STATES[self.name][rotation % 4]:
            yield x + cx, y + cy

    def copy(self) -> "Piece":
        clone = Piece(self.name, self.x, self.y)
        clone.rotation = self.rotation
        return clone
