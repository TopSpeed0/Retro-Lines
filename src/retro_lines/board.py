"""Board state and the rules: gravity, locking, line clears, scoring."""

from __future__ import annotations

from dataclasses import dataclass, field

from .pieces import KICKS, Bag, Piece

WIDTH = 10
HEIGHT = 20
HIDDEN = 2  # rows above the visible field where pieces spawn

# Classic line-clear values, multiplied by level.
LINE_SCORE = {1: 100, 2: 300, 3: 500, 4: 800}
# Seconds per gravity step, indexed by level. Level 15+ holds at the last value.
SPEEDS = [0.80, 0.72, 0.63, 0.55, 0.47, 0.38, 0.30, 0.22, 0.13, 0.10,
          0.083, 0.083, 0.083, 0.067, 0.067, 0.05]
LOCK_DELAY = 0.5


@dataclass
class Game:
    seed: int | None = None
    grid: list[list[int]] = field(default_factory=list)
    bag: Bag = field(default_factory=Bag)
    piece: Piece | None = None
    held: str | None = None
    hold_used: bool = False
    score: int = 0
    lines: int = 0
    level: int = 1
    over: bool = False
    paused: bool = False
    last_clear: int = 0
    on_floor_since: float | None = None

    def __post_init__(self) -> None:
        self.bag = Bag(self.seed)
        self.reset()

    # ------------------------------------------------------------------ setup

    def reset(self) -> None:
        self.grid = [[0] * WIDTH for _ in range(HEIGHT + HIDDEN)]
        self.bag = Bag(self.seed)
        self.score = self.lines = 0
        self.level = 1
        self.over = self.paused = False
        self.held = None
        self.hold_used = False
        self.last_clear = 0
        self.on_floor_since = None
        self.piece = None
        self.spawn()

    def spawn(self, name: str | None = None) -> None:
        name = name or self.bag.take()
        self.piece = Piece(name, x=3, y=0)
        self.hold_used = False
        self.on_floor_since = None
        if self.collides(self.piece):
            self.over = True

    # ------------------------------------------------------------- collisions

    def collides(self, piece: Piece, rotation=None, x=None, y=None) -> bool:
        for cx, cy in piece.cells(rotation, x, y):
            if cx < 0 or cx >= WIDTH or cy >= HEIGHT + HIDDEN:
                return True
            if cy >= 0 and self.grid[cy][cx]:
                return True
        return False

    def grounded(self) -> bool:
        return self.piece is not None and self.collides(self.piece, y=self.piece.y + 1)

    # ------------------------------------------------------------------ moves

    def move(self, dx: int, dy: int = 0) -> bool:
        if self.over or self.paused or not self.piece:
            return False
        if self.collides(self.piece, x=self.piece.x + dx, y=self.piece.y + dy):
            return False
        self.piece.x += dx
        self.piece.y += dy
        if not self.grounded():
            self.on_floor_since = None
        return True

    def rotate(self, direction: int = 1) -> bool:
        if self.over or self.paused or not self.piece:
            return False
        target = (self.piece.rotation + direction) % 4
        for dx, dy in KICKS:
            if not self.collides(self.piece, rotation=target,
                                 x=self.piece.x + dx, y=self.piece.y + dy):
                self.piece.rotation = target
                self.piece.x += dx
                self.piece.y += dy
                if not self.grounded():
                    self.on_floor_since = None
                return True
        return False

    def soft_drop(self) -> None:
        if self.move(0, 1):
            self.score += 1

    def hard_drop(self, now: float) -> None:
        if self.over or self.paused or not self.piece:
            return
        dropped = 0
        while self.move(0, 1):
            dropped += 1
        self.score += dropped * 2
        self.lock(now, force=True)

    def hold(self) -> None:
        if self.over or self.paused or not self.piece or self.hold_used:
            return
        swap = self.held
        self.held = self.piece.name
        self.spawn(swap)
        self.hold_used = True

    def ghost_y(self) -> int:
        if not self.piece:
            return 0
        y = self.piece.y
        while not self.collides(self.piece, y=y + 1):
            y += 1
        return y

    # ------------------------------------------------------------------- tick

    def lock(self, now: float, force: bool = False) -> None:
        """Freeze the piece into the grid, clear full rows, hand out the next piece."""
        if not self.piece:
            return
        if not force:
            if self.on_floor_since is None:
                self.on_floor_since = now
                return
            if now - self.on_floor_since < LOCK_DELAY:
                return

        landed = list(self.piece.cells())
        for cx, cy in landed:
            # move() and rotate() keep pieces in bounds, so this only guards against a
            # future bug turning into a crash that costs someone their run.
            if 0 <= cy < len(self.grid) and 0 <= cx < WIDTH:
                self.grid[cy][cx] = self.piece.color

        # "lock out": a piece that comes to rest entirely above the visible field means
        # the stack has grown out of the board, even if the next spawn would still fit.
        locked_out = all(cy < HIDDEN for _, cy in landed)

        kept = [row for row in self.grid if not all(row)]
        cleared = len(self.grid) - len(kept)
        if cleared:
            self.grid = [[0] * WIDTH for _ in range(cleared)] + kept
            self.lines += cleared
            self.score += LINE_SCORE.get(cleared, 800) * self.level
            self.level = 1 + self.lines // 10
        self.last_clear = cleared
        if locked_out and not cleared:
            self.over = True
            self.piece = None
            return
        self.spawn()

    def speed(self) -> float:
        return SPEEDS[min(self.level - 1, len(SPEEDS) - 1)]

    def tick(self, now: float) -> None:
        """One gravity step."""
        if self.over or self.paused or not self.piece:
            return
        if self.collides(self.piece, y=self.piece.y + 1):
            self.lock(now)
        else:
            self.piece.y += 1
            self.on_floor_since = None
