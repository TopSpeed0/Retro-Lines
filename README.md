# Retro Lines

**A line-clearing puzzle game.** Opens in its own window, same retro palette as the rest of the set —
bevelled colour blocks, a ghost piece, a 7-bag randomiser, hold, lock delay, and a high score that
survives you closing it.

```bash
uvx --from https://github.com/TopSpeed0/Retro-Lines/archive/refs/heads/main.zip retro-lines
```

Zero setup: `uv` brings its own Python, `tkinter` and `curses` are standard library, and on Windows `uv`
quietly adds the one shim the console mode needs there. Nothing to install, nothing left behind.

| flag | |
|---|---|
| *(none)* | the window |
| `--tui` | the terminal version |
| `--seed 42` | a fixed piece order, same game every time |
| `--level 8` | start fast |

It also plays in the terminal, if that is where you live — same game, same rules:

```
  RETRO LINES v1.0.0   close the lines

  ┌────────────────────┐   SCORE
  │                    │   12,340
  │        ██          │
  │      ██████        │   LINES    LEVEL
  │                    │   42       5
  │                    │
  │                    │   NEXT
  │      ▓▓▓▓▓▓        │   ████
  │  ████████████████  │
  │  ██████████████    │   HOLD
  └────────────────────┘   ██
                           ██
                           BEST
                           98,120
```

## Controls

| key | |
|---|---|
| `←` `→` | move |
| `↓` | soft drop (+1 per cell) |
| `space` | hard drop (+2 per cell) |
| `z` / `x` | rotate counter-clockwise / clockwise |
| `c` | hold — swap the piece aside, once per piece |
| `p` | pause |
| `r` | restart |
| `q` | quit |

`a s d w` and `h j k l` work too, and `Escape` pauses. Every key is listed in `KEYMAP` in
`ui_tk.py`, one line per action, if you want to remap them.

## The rules it actually implements

- **7-bag randomiser** — every piece appears once per bag, so you never wait ten turns for an I.
- **Ghost piece** — a dim outline showing exactly where a hard drop lands.
- **Wall kicks** — rotating against a wall or the stack nudges the piece instead of refusing.
- **Lock delay** — half a second on the floor before a piece sets, so you can still slide it in.
- **Lock out and block out** — the game ends when a piece rests entirely above the field, or spawns into
  something. Clearing a line on the way down saves you.
- **Scoring** — 100 / 300 / 500 / 800 per 1–4 lines, multiplied by level. A level every 10 lines, and
  gravity tightens from 0.8s per row down to 0.05s.

Your best score lands in `~/.retro-lines`.

## How it is built

- `pieces.py` — the seven tetrominoes, their four rotation states each, and the bag.
- `board.py` — pure game rules. No curses import at all, which is why it can be tested without a terminal.
- `ui_tk.py` — the window: a canvas board with bevelled blocks, the sidebar, and the overlays.
- `ui.py` — the console screen. Falls back from box-drawing characters to ASCII when the terminal is not
  UTF-8, and from 256 colours to the basic 8.
- `cli.py` — picks a front end and runs the loop. Gravity is driven by a monotonic clock while input is
  polled at ~60Hz, so keys stay responsive at level 20 and the fall rate never depends on frame timing.

Verified by a greedy bot playing 600 pieces: 238 lines, level 24, no crash; by driving the console screen
inside a pseudo-terminal; and by exercising every window action against a live Tk instance.

## Local development

```bash
uv run retro-lines
```

If the checkout lives on a drive that both Windows and WSL can see, do not let them share one
`.venv`. `uv run` builds the environment for whichever side ran it, and the other side then fails on
files it cannot touch — Windows chokes on Linux's `lib64` symlink with `Access is denied (os error 5)`.
Either give each side its own environment:

```bash
UV_PROJECT_ENVIRONMENT=.venv-linux uv run retro-lines     # in WSL
```

or skip the project environment altogether, which is what the published command does anyway:

```bash
uvx --from . retro-lines
```

To recover from a venv the other platform created, delete it from that platform: `wsl -- rm -rf
/mnt/i/Retro-Lines/.venv`.
