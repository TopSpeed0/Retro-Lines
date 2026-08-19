# Retro Lines

**A line-clearing puzzle game in the terminal.** Same retro palette as the rest of the set — colour blocks,
a ghost piece, a 7-bag randomiser, hold, lock delay, and a high score that survives you closing the window.

```bash
uvx --from https://github.com/TopSpeed0/Retro-Lines/archive/refs/heads/main.zip retro-lines
```

Zero setup: `uv` brings its own Python, `curses` is standard library, and on Windows `uv` quietly adds the
one shim that platform needs. Nothing to install, nothing left behind.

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

`a s d w` and `h j k l` work too, if your hands live there.

## The rules it actually implements

- **7-bag randomiser** — every piece appears once per bag, so you never wait ten turns for an I.
- **Ghost piece** — a dim outline showing exactly where a hard drop lands.
- **Wall kicks** — rotating against a wall or the stack nudges the piece instead of refusing.
- **Lock delay** — half a second on the floor before a piece sets, so you can still slide it in.
- **Lock out and block out** — the game ends when a piece rests entirely above the field, or spawns into
  something. Clearing a line on the way down saves you.
- **Scoring** — 100 / 300 / 500 / 800 per 1–4 lines, multiplied by level. A level every 10 lines, and
  gravity tightens from 0.8s per row down to 0.05s.

## Options

```bash
retro-lines --seed 42     # a fixed piece order, same game every time
retro-lines --level 8     # start fast
```

The best score lands in `~/.retro-lines`.

## How it is built

- `pieces.py` — the seven tetrominoes, their four rotation states each, and the bag.
- `board.py` — pure game rules. No curses import at all, which is why it can be tested without a terminal.
- `ui.py` — the screen: board, sidebar, overlays. Falls back from box-drawing characters to ASCII when the
  terminal is not UTF-8, and from 256 colours to the basic 8.
- `cli.py` — the loop. Input is polled at ~60Hz independently of gravity, so keys stay responsive at level 20.

Verified by a greedy bot playing 600 pieces: 238 lines, level 24, no crash — and by driving the real screen
inside a pseudo-terminal to check what it paints.

## Local development

```bash
uv run retro-lines
```
