"""The curses screen: board, sidebar, overlays. Same palette as the rest of the retro set."""

from __future__ import annotations

import curses
import json
import locale
import time
from pathlib import Path

from . import __version__
from .board import HEIGHT, HIDDEN, WIDTH, Game
from .pieces import COLOR_OF, STATES

SCORE_FILE = Path.home() / ".retro-lines"

# UI colour pairs live above the seven piece pairs and their seven outline pairs.
SOLID = {name: index for name, index in COLOR_OF.items()}          # 1..7
OUTLINE = {name: COLOR_OF[name] + 7 for name in COLOR_OF}          # 8..14
C_ACCENT, C_MUTED, C_NORMAL, C_WARN, C_OK = 15, 16, 17, 18, 19

BOX_UNICODE = {"tl": "┌", "tr": "┐", "bl": "└", "br": "┘", "h": "─", "v": "│", "ghost": "▓▓"}
BOX_ASCII = {"tl": "+", "tr": "+", "bl": "+", "br": "+", "h": "-", "v": "|", "ghost": "[]"}

CLEAR_WORDS = {1: "LINE", 2: "DOUBLE", 3: "TRIPLE", 4: "TETRIS!"}
HELP = "left/right move   down soft   space drop   z x rotate   c hold   p pause   r restart   q quit"

BOARD_TOP = 2
BOARD_LEFT = 2
SIDEBAR = BOARD_LEFT + WIDTH * 2 + 4
MIN_HEIGHT = BOARD_TOP + HEIGHT + 4
MIN_WIDTH = SIDEBAR + 20


def _colors() -> dict[str, int]:
    """Nicer hues when the terminal has 256 of them, honest 8-colour fallback when it does not."""
    if curses.COLORS >= 256:
        return {"I": 45, "O": 220, "T": 141, "S": 78, "Z": 203, "J": 33, "L": 208}
    return {
        "I": curses.COLOR_CYAN, "O": curses.COLOR_YELLOW, "T": curses.COLOR_MAGENTA,
        "S": curses.COLOR_GREEN, "Z": curses.COLOR_RED, "J": curses.COLOR_BLUE,
        "L": curses.COLOR_WHITE,
    }


class Screen:
    def __init__(self, stdscr, game: Game) -> None:
        self.scr = stdscr
        self.game = game
        self.glyphs = BOX_UNICODE if "utf" in (locale.getpreferredencoding() or "").lower() else BOX_ASCII
        self.flash_until = 0.0
        self.flash_word = ""
        self.best = self._load_best()
        self._init_colors()

    # -------------------------------------------------------------- plumbing

    def _init_colors(self) -> None:
        curses.start_color()
        curses.use_default_colors()
        hues = _colors()
        for name, pair in SOLID.items():
            curses.init_pair(pair, curses.COLOR_BLACK, hues[name])   # solid block
            curses.init_pair(OUTLINE[name], hues[name], -1)          # ghost / preview outline
        curses.init_pair(C_ACCENT, curses.COLOR_MAGENTA, -1)
        curses.init_pair(C_MUTED, curses.COLOR_CYAN, -1)
        curses.init_pair(C_NORMAL, curses.COLOR_WHITE, -1)
        curses.init_pair(C_WARN, curses.COLOR_YELLOW, -1)
        curses.init_pair(C_OK, curses.COLOR_GREEN, -1)

    def _load_best(self) -> dict:
        try:
            return json.loads(SCORE_FILE.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 - a missing or mangled file just means no record yet
            return {"score": 0, "lines": 0, "level": 1}

    def save_best(self) -> bool:
        if self.game.score <= self.best.get("score", 0):
            return False
        self.best = {"score": self.game.score, "lines": self.game.lines, "level": self.game.level}
        try:
            SCORE_FILE.write_text(json.dumps(self.best), encoding="utf-8")
        except OSError:
            pass
        return True

    def celebrate(self, cleared: int) -> None:
        if cleared:
            self.flash_word = CLEAR_WORDS.get(cleared, "")
            self.flash_until = time.monotonic() + 1.2

    def _put(self, row: int, col: int, text: str, pair: int = C_NORMAL, bold: bool = False) -> None:
        height, width = self.scr.getmaxyx()
        if not (0 <= row < height) or col >= width or col < 0:
            return
        attr = curses.color_pair(pair) | (curses.A_BOLD if bold else 0)
        try:
            self.scr.addstr(row, col, text[: width - col - 1], attr)
        except curses.error:  # writing the very last cell always raises
            pass

    def _block(self, row: int, col: int, pair: int, text: str = "  ") -> None:
        self._put(row, col, text, pair)

    # ------------------------------------------------------------------ draw

    def draw(self) -> None:
        self.scr.erase()
        height, width = self.scr.getmaxyx()
        if height < MIN_HEIGHT or width < MIN_WIDTH:
            self._put(0, 0, f"terminal too small - need {MIN_WIDTH}x{MIN_HEIGHT}, "
                            f"have {width}x{height}", C_WARN, bold=True)
            self.scr.refresh()
            return

        self._put(0, BOARD_LEFT, "RETRO LINES", C_ACCENT, bold=True)
        self._put(0, BOARD_LEFT + 12, f"v{__version__}   close the lines", C_MUTED)

        self._draw_frame()
        self._draw_stack()
        self._draw_ghost()
        self._draw_piece()
        self._draw_sidebar()

        self._put(height - 1, BOARD_LEFT, HELP, C_MUTED)

        if self.game.over:
            self._overlay("GAME OVER", [
                f"score {self.game.score:,}",
                f"{self.game.lines} lines, level {self.game.level}",
                "",
                "r  play again      q  quit",
            ])
        elif self.game.paused:
            self._overlay("PAUSED", ["", "p  resume      q  quit"])
        self.scr.refresh()

    def _draw_frame(self) -> None:
        g = self.glyphs
        inner = WIDTH * 2
        self._put(BOARD_TOP - 1, BOARD_LEFT - 1, g["tl"] + g["h"] * inner + g["tr"], C_MUTED)
        for row in range(HEIGHT):
            self._put(BOARD_TOP + row, BOARD_LEFT - 1, g["v"], C_MUTED)
            self._put(BOARD_TOP + row, BOARD_LEFT + inner, g["v"], C_MUTED)
        self._put(BOARD_TOP + HEIGHT, BOARD_LEFT - 1, g["bl"] + g["h"] * inner + g["br"], C_MUTED)

    def _draw_stack(self) -> None:
        for y in range(HIDDEN, HEIGHT + HIDDEN):
            for x in range(WIDTH):
                cell = self.game.grid[y][x]
                if cell:
                    self._block(BOARD_TOP + y - HIDDEN, BOARD_LEFT + x * 2, cell)

    def _draw_ghost(self) -> None:
        piece = self.game.piece
        if not piece or self.game.over:
            return
        ghost_y = self.game.ghost_y()
        if ghost_y == piece.y:
            return
        pair = OUTLINE[piece.name]
        for x, y in piece.cells(y=ghost_y):
            if y >= HIDDEN:
                self._block(BOARD_TOP + y - HIDDEN, BOARD_LEFT + x * 2, pair, self.glyphs["ghost"])

    def _draw_piece(self) -> None:
        piece = self.game.piece
        if not piece:
            return
        for x, y in piece.cells():
            if y >= HIDDEN:
                self._block(BOARD_TOP + y - HIDDEN, BOARD_LEFT + x * 2, piece.color)

    def _mini(self, row: int, col: int, name: str | None, label: str) -> int:
        """Draw a 4-row preview box. Returns the row just below it."""
        self._put(row, col, label, C_MUTED)
        if name:
            cells = STATES[name][0]
            top = min(y for _, y in cells)
            left = min(x for x, _ in cells)
            for x, y in cells:
                self._block(row + 1 + y - top, col + (x - left) * 2, COLOR_OF[name])
        return row + 4

    def _draw_sidebar(self) -> None:
        col = SIDEBAR
        row = BOARD_TOP

        self._put(row, col, "SCORE", C_MUTED)
        self._put(row + 1, col, f"{self.game.score:,}", C_NORMAL, bold=True)

        self._put(row + 3, col, "LINES", C_MUTED)
        self._put(row + 4, col, str(self.game.lines), C_NORMAL, bold=True)
        self._put(row + 3, col + 9, "LEVEL", C_MUTED)
        self._put(row + 4, col + 9, str(self.game.level), C_ACCENT, bold=True)

        after_next = self._mini(row + 6, col, self.game.bag.peek(1)[0], "NEXT")
        after_hold = self._mini(after_next + 1, col, self.game.held, "HOLD")

        if self.game.hold_used and self.game.held:
            self._put(after_hold, col, "(used)", C_MUTED)

        best = self.best.get("score", 0)
        self._put(after_hold + 2, col, "BEST", C_MUTED)
        self._put(after_hold + 3, col, f"{best:,}", C_OK if self.game.score >= best else C_NORMAL)

        if time.monotonic() < self.flash_until and self.flash_word:
            self._put(after_hold + 5, col, self.flash_word, C_WARN, bold=True)

    def _overlay(self, title: str, lines: list[str]) -> None:
        width = max(len(title), *(len(line) for line in lines), 22) + 4
        height = len(lines) + 4
        top = BOARD_TOP + (HEIGHT - height) // 2
        left = BOARD_LEFT + (WIDTH * 2 - width) // 2
        g = self.glyphs

        self._put(top, left, g["tl"] + g["h"] * (width - 2) + g["tr"], C_ACCENT)
        for index in range(height - 2):
            self._put(top + 1 + index, left, g["v"] + " " * (width - 2) + g["v"], C_ACCENT)
        self._put(top + height - 1, left, g["bl"] + g["h"] * (width - 2) + g["br"], C_ACCENT)

        self._put(top + 1, left + (width - len(title)) // 2, title, C_ACCENT, bold=True)
        for index, line in enumerate(lines):
            self._put(top + 3 + index, left + (width - len(line)) // 2, line, C_NORMAL)
