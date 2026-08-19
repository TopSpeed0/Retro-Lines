"""Entry point and the game loop."""

from __future__ import annotations

import argparse
import curses
import locale
import sys
import time

from . import __version__
from .board import Game
from .ui import Screen

POLL_MS = 16  # ~60 input polls a second, so keys feel immediate at any drop speed

LEFT = (curses.KEY_LEFT, ord("a"), ord("h"))
RIGHT = (curses.KEY_RIGHT, ord("d"), ord("l"))
DOWN = (curses.KEY_DOWN, ord("s"), ord("j"))
ROTATE_CW = (curses.KEY_UP, ord("x"), ord("w"), ord("k"))
ROTATE_CCW = (ord("z"),)


def _loop(stdscr, seed: int | None, level: int) -> int:
    curses.curs_set(0)
    stdscr.timeout(POLL_MS)
    game = Game(seed=seed)
    if level > 1:
        game.level = level
    screen = Screen(stdscr, game)

    last_gravity = time.monotonic()
    while True:
        now = time.monotonic()
        key = stdscr.getch()

        if key in (ord("q"), ord("Q")):
            screen.save_best()
            return 0
        if key in (ord("r"), ord("R")):
            screen.save_best()
            game.reset()
            if level > 1:
                game.level = level
            last_gravity = now
        elif key in (ord("p"), ord("P")) and not game.over:
            game.paused = not game.paused
            last_gravity = now
        elif key == curses.KEY_RESIZE:
            stdscr.clear()
        elif not game.over and not game.paused:
            if key in LEFT:
                game.move(-1)
            elif key in RIGHT:
                game.move(1)
            elif key in DOWN:
                game.soft_drop()
                last_gravity = now
            elif key in ROTATE_CW:
                game.rotate(1)
            elif key in ROTATE_CCW:
                game.rotate(-1)
            elif key == ord(" "):
                game.hard_drop(now)
                screen.celebrate(game.last_clear)
                last_gravity = now
            elif key in (ord("c"), ord("C")):
                game.hold()

        if not game.over and not game.paused:
            if game.grounded():
                # lock() is a no-op until the lock delay has elapsed, which is what
                # gives you that last moment to slide a piece into place.
                before = game.lines
                game.lock(now)
                if game.lines != before:
                    screen.celebrate(game.last_clear)
                last_gravity = now
            elif now - last_gravity >= game.speed():
                game.tick(now)
                last_gravity = now

        if game.over:
            screen.save_best()

        screen.draw()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="retro-lines",
        description="A line-clearing puzzle game for the terminal.",
        epilog="controls:\n"
               "  left/right  move        z / x   rotate\n"
               "  down        soft drop   space   hard drop\n"
               "  c           hold        p       pause\n"
               "  r           restart     q       quit\n",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"retro-lines {__version__}")
    parser.add_argument("--seed", type=int, help="fixed piece order, for a repeatable run")
    parser.add_argument("--level", type=int, default=1, help="start at this level (default: 1)")
    parser.add_argument("--tui", action="store_true", help="play in the terminal instead of a window")
    parser.add_argument("--gui", action="store_true", help="force the window (the default)")
    args = parser.parse_args(argv)

    level = max(1, args.level)
    if not args.tui:
        try:
            from . import ui_tk

            return ui_tk.run(args.seed, level)
        except Exception as exc:  # noqa: BLE001 - no display, no tkinter: fall back, do not die
            if args.gui:
                print(f"[x] could not open a window: {exc}", file=sys.stderr)
                return 2
            print(f"[i] no window available ({exc}); playing in the terminal.", file=sys.stderr)

    locale.setlocale(locale.LC_ALL, "")
    try:
        return curses.wrapper(_loop, args.seed, level)
    except KeyboardInterrupt:
        return 130
    except ImportError:
        print("[x] no curses available. On Windows, `uv` installs windows-curses for you.",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
