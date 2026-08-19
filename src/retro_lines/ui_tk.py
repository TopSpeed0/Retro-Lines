"""The desktop window. Same rules engine as the console UI, same palette as the retro set."""

from __future__ import annotations

import json
import time
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont

from . import __version__
from .board import HEIGHT, HIDDEN, WIDTH, Game
from .pieces import COLOR_OF, STATES

BG = "#0f1116"
PANEL = "#181c26"
WELL = "#0b0d12"
GRID = "#191e2a"
FG = "#e7eaf3"
MUTED = "#8b93a7"
ACCENT = "#8c5cff"
ACCENT_HI = "#a37bff"
OK_C = "#3ddc97"
WARN_C = "#ffc857"

HUES = {
    "I": "#22d3ee", "O": "#fbbf24", "T": "#a78bfa", "S": "#4ade80",
    "Z": "#fb7185", "J": "#60a5fa", "L": "#fb923c",
}
HUE_BY_INDEX = {index: HUES[name] for name, index in COLOR_OF.items()}

CELL = 30
PAD = 14
SIDEBAR = 210
SCORE_FILE = Path.home() / ".retro-lines"


def _enable_dpi_awareness() -> None:
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001 - cosmetic only
        pass


class App(tk.Tk):
    def __init__(self, seed: int | None = None, start_level: int = 1) -> None:
        super().__init__()
        self.title(f"Retro Lines  v{__version__}")
        self.configure(bg=BG)
        self.resizable(False, False)

        self.game = Game(seed=seed)
        self.start_level = start_level
        if start_level > 1:
            self.game.level = start_level
        self.best = self._load_best()
        self.flash_word = ""
        self.flash_until = 0.0
        self.last_gravity = time.monotonic()

        self._build_fonts()
        self._build_ui()
        self._bind_keys()
        self.after(16, self._tick)

    # ------------------------------------------------------------- plumbing

    def _build_fonts(self) -> None:
        families = set(tkfont.families())
        # A blocky face sells the arcade look; fall back through what Windows and Linux ship.
        for name in ("Consolas", "DejaVu Sans Mono", "Liberation Mono", "Courier New"):
            if name in families:
                mono = name
                break
        else:
            mono = "TkFixedFont"
        self.f_title = tkfont.Font(family=mono, size=17, weight="bold")
        self.f_label = tkfont.Font(family=mono, size=9)
        self.f_value = tkfont.Font(family=mono, size=18, weight="bold")
        self.f_small = tkfont.Font(family=mono, size=8)
        self.f_over = tkfont.Font(family=mono, size=20, weight="bold")

    def _load_best(self) -> dict:
        try:
            return json.loads(SCORE_FILE.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return {"score": 0, "lines": 0, "level": 1}

    def save_best(self) -> None:
        if self.game.score > self.best.get("score", 0):
            self.best = {"score": self.game.score, "lines": self.game.lines,
                         "level": self.game.level}
            try:
                SCORE_FILE.write_text(json.dumps(self.best), encoding="utf-8")
            except OSError:
                pass

    # -------------------------------------------------------------------- ui

    def _build_ui(self) -> None:
        board_w = WIDTH * CELL
        board_h = HEIGHT * CELL

        header = tk.Frame(self, bg=BG)
        header.pack(fill="x", padx=PAD, pady=(PAD, 6))
        tk.Label(header, text="RETRO LINES", font=self.f_title, bg=BG, fg=ACCENT).pack(side="left")
        tk.Label(header, text="close the lines", font=self.f_small, bg=BG, fg=MUTED).pack(
            side="left", padx=(10, 0), pady=(8, 0)
        )

        body = tk.Frame(self, bg=BG)
        body.pack(padx=PAD, pady=(0, PAD))

        self.canvas = tk.Canvas(body, width=board_w, height=board_h, bg=WELL,
                                highlightthickness=2, highlightbackground=PANEL)
        self.canvas.pack(side="left")

        side = tk.Frame(body, bg=BG, width=SIDEBAR)
        side.pack(side="left", fill="y", padx=(PAD, 0))

        self.score_var = tk.StringVar(value="0")
        self.lines_var = tk.StringVar(value="0")
        self.level_var = tk.StringVar(value="1")
        self.best_var = tk.StringVar(value=f"{self.best.get('score', 0):,}")
        self.flash_var = tk.StringVar(value="")

        self._stat(side, "SCORE", self.score_var, FG)
        row = tk.Frame(side, bg=BG)
        row.pack(fill="x", pady=(10, 0))
        self._stat(row, "LINES", self.lines_var, FG, side="left")
        self._stat(row, "LEVEL", self.level_var, ACCENT_HI, side="left", padx=(24, 0))

        tk.Label(side, textvariable=self.flash_var, font=self.f_label, bg=BG, fg=WARN_C).pack(
            anchor="w", pady=(6, 0)
        )

        self.next_canvas = self._preview(side, "NEXT")
        self.hold_canvas = self._preview(side, "HOLD")
        self._stat(side, "BEST", self.best_var, OK_C, pady=(12, 0))

        keys = (
            "← →   move\n"
            "↓      soft drop\n"
            "space  hard drop\n"
            "z / x  rotate\n"
            "c      hold\n"
            "p      pause\n"
            "r      restart\n"
            "q      quit"
        )
        tk.Label(side, text=keys, font=self.f_small, bg=BG, fg=MUTED, justify="left").pack(
            anchor="w", pady=(14, 0)
        )

    def _stat(self, parent, label, var, color, side=None, padx=0, pady=(0, 0)):
        box = tk.Frame(parent, bg=BG)
        box.pack(side=side, anchor="w", padx=padx, pady=pady) if side else box.pack(
            anchor="w", fill="x", pady=pady
        )
        tk.Label(box, text=label, font=self.f_label, bg=BG, fg=MUTED).pack(anchor="w")
        tk.Label(box, textvariable=var, font=self.f_value, bg=BG, fg=color).pack(anchor="w")
        return box

    def _preview(self, parent, label) -> tk.Canvas:
        tk.Label(parent, text=label, font=self.f_label, bg=BG, fg=MUTED).pack(
            anchor="w", pady=(12, 2)
        )
        canvas = tk.Canvas(parent, width=4 * 22 + 8, height=2 * 22 + 8, bg=PANEL,
                           highlightthickness=0)
        canvas.pack(anchor="w")
        return canvas

    # Every action is a named method, and the keys that reach it are just data. Handy for
    # remapping, and it means the actions can be tested without synthesising key events -
    # which Tk will not do for plain letters on Windows anyway.
    KEYMAP = {
        "move_left": ("<Left>", "a", "A", "h", "H"),
        "move_right": ("<Right>", "d", "D", "l", "L"),
        "soft_drop": ("<Down>", "s", "S", "j", "J"),
        "rotate_cw": ("<Up>", "x", "X", "w", "W", "k", "K"),
        "rotate_ccw": ("z", "Z"),
        "hard_drop": ("<space>",),
        "hold": ("c", "C"),
        "toggle_pause": ("p", "P", "<Escape>"),
        "restart": ("r", "R"),
        "quit_game": ("q", "Q"),
    }

    def _bind_keys(self) -> None:
        for action, sequences in self.KEYMAP.items():
            handler = getattr(self, action)
            for sequence in sequences:
                self.bind_all(sequence, lambda _event, fn=handler: fn())
        self.protocol("WM_DELETE_WINDOW", self.quit_game)

    # --------------------------------------------------------------- actions

    def move_left(self) -> None:
        self.game.move(-1)

    def move_right(self) -> None:
        self.game.move(1)

    def soft_drop(self) -> None:
        self.game.soft_drop()

    def rotate_cw(self) -> None:
        self.game.rotate(1)

    def rotate_ccw(self) -> None:
        self.game.rotate(-1)

    def hold(self) -> None:
        self.game.hold()

    def hard_drop(self) -> None:
        before = self.game.lines
        self.game.hard_drop(time.monotonic())
        if self.game.lines != before:
            self._celebrate(self.game.last_clear)
        self.last_gravity = time.monotonic()

    def toggle_pause(self) -> None:
        if not self.game.over:
            self.game.paused = not self.game.paused
            self.last_gravity = time.monotonic()

    def restart(self) -> None:
        self.save_best()
        self.game.reset()
        if self.start_level > 1:
            self.game.level = self.start_level
        self.best_var.set(f"{self.best.get('score', 0):,}")
        self.last_gravity = time.monotonic()

    def quit_game(self) -> None:
        self.save_best()
        self.destroy()

    def _celebrate(self, cleared: int) -> None:
        words = {1: "LINE", 2: "DOUBLE", 3: "TRIPLE", 4: "TETRIS!"}
        if cleared:
            self.flash_word = words.get(cleared, "")
            self.flash_until = time.monotonic() + 1.2

    # ------------------------------------------------------------------ loop

    def _tick(self) -> None:
        now = time.monotonic()
        game = self.game
        if not game.over and not game.paused:
            if game.grounded():
                before = game.lines
                game.lock(now)
                if game.lines != before:
                    self._celebrate(game.last_clear)
                self.last_gravity = now
            elif now - self.last_gravity >= game.speed():
                game.tick(now)
                self.last_gravity = now
        if game.over:
            self.save_best()
        self._draw()
        self.after(16, self._tick)

    # ------------------------------------------------------------------ draw

    def _cell(self, canvas, col, row, hue, size=CELL, ghost=False) -> None:
        x, y = col * size, row * size
        if ghost:
            canvas.create_rectangle(x + 2, y + 2, x + size - 2, y + size - 2,
                                    outline=hue, width=2)
            return
        canvas.create_rectangle(x, y, x + size, y + size, fill=hue, outline=WELL, width=1)
        # a lighter lip on the top-left edge - the bevel that makes it read as a block
        canvas.create_line(x + 2, y + size - 3, x + 2, y + 2, x + size - 3, y + 2,
                           fill="#ffffff", width=2, stipple="gray50")

    def _draw(self) -> None:
        canvas = self.canvas
        canvas.delete("all")

        for x in range(1, WIDTH):
            canvas.create_line(x * CELL, 0, x * CELL, HEIGHT * CELL, fill=GRID)
        for y in range(1, HEIGHT):
            canvas.create_line(0, y * CELL, WIDTH * CELL, y * CELL, fill=GRID)

        game = self.game
        for y in range(HIDDEN, HEIGHT + HIDDEN):
            for x in range(WIDTH):
                value = game.grid[y][x]
                if value:
                    self._cell(canvas, x, y - HIDDEN, HUE_BY_INDEX[value])

        if game.piece and not game.over:
            ghost_y = game.ghost_y()
            hue = HUES[game.piece.name]
            if ghost_y != game.piece.y:
                for x, y in game.piece.cells(y=ghost_y):
                    if y >= HIDDEN:
                        self._cell(canvas, x, y - HIDDEN, hue, ghost=True)
            for x, y in game.piece.cells():
                if y >= HIDDEN:
                    self._cell(canvas, x, y - HIDDEN, hue)

        self.score_var.set(f"{game.score:,}")
        self.lines_var.set(str(game.lines))
        self.level_var.set(str(game.level))
        self.best_var.set(f"{max(self.best.get('score', 0), game.score):,}")
        self.flash_var.set(self.flash_word if time.monotonic() < self.flash_until else "")

        self._draw_preview(self.next_canvas, game.bag.peek(1)[0])
        self._draw_preview(self.hold_canvas, game.held)

        if game.over:
            self._banner("GAME OVER", f"{game.score:,} points   -   r to play again")
        elif game.paused:
            self._banner("PAUSED", "p to resume")

    def _draw_preview(self, canvas: tk.Canvas, name: str | None) -> None:
        canvas.delete("all")
        if not name:
            return
        cells = STATES[name][0]
        top = min(y for _, y in cells)
        left = min(x for x, _ in cells)
        span = max(x for x, _ in cells) - left + 1
        offset = (4 - span) * 22 // 2
        for x, y in cells:
            gx, gy = (x - left) * 22 + 4 + offset, (y - top) * 22 + 4
            canvas.create_rectangle(gx, gy, gx + 22, gy + 22, fill=HUES[name], outline=PANEL)

    def _banner(self, title: str, subtitle: str) -> None:
        width, height = WIDTH * CELL, HEIGHT * CELL
        self.canvas.create_rectangle(0, height // 2 - 62, width, height // 2 + 62,
                                     fill=PANEL, outline=ACCENT, width=2)
        self.canvas.create_text(width // 2, height // 2 - 20, text=title,
                                font=self.f_over, fill=ACCENT)
        self.canvas.create_text(width // 2, height // 2 + 22, text=subtitle,
                                font=self.f_label, fill=FG)


def run(seed: int | None = None, level: int = 1) -> int:
    _enable_dpi_awareness()
    App(seed, level).mainloop()
    return 0
