# Chess Vision

Reads a chess board from your screen and shows Stockfish's best move. Made for playing bots, solving puzzles and reviewing games.

![Chess Vision showing a knight move](preview.png)

## Features

- Works with flat 2D boards on your main monitor
- Learns your piece set from the starting position
- Draws the move as an arrow and shows the evaluation
- Works as White or Black

## Installation (Windows)

### 1. Install Python

1. Download Python from https://www.python.org/downloads/
2. Run the installer. If you see **Add Python to PATH**, tick it.

### 2. Download Chess Vision

1. On this page, click **Code > Download ZIP**.
2. Right-click the ZIP and choose **Extract All**.

### 3. Download Stockfish

Stockfish is the free chess engine that picks the moves. It isn't included here.

1. Go to https://stockfishchess.org/download/
2. Under Windows, download the **AVX2** version. If it doesn't run on your PC, try another Windows version from the same page.
3. Right-click the downloaded ZIP and choose **Extract All**.
4. Move the extracted `stockfish` folder into the Chess Vision folder.

It should look like this:

```
chess-vision/
├── chess_helper.py
├── requirements.txt
├── README.md
└── stockfish/
    └── stockfish-windows-....exe
```

### 4. Install the requirements

1. Open the folder that contains `chess_helper.py`.
2. Click the address bar, type `cmd` and press Enter.
3. Run this (only needed once):

```
python -m pip install -r requirements.txt
```

## Tutorial

### Start

1. Open a new game on your main monitor, with every piece on its starting square.
2. In the terminal, run:

```
python chess_helper.py
```

### Calibrate

1. Make sure nothing is covering the board, including the terminal.
2. Press Enter, then type `w` or `b` for the color at the bottom.
3. In the screenshot that opens, drag from the top-left corner of the board to the bottom-right corner. Only include the squares.
4. Press Enter and wait for **Ready**.

### Play

1. Wait for the pieces to stop moving.
2. Click the Chess Vision window and press Space.
3. Play the move shown by the arrow.

## Controls

| Key   | Action                  |
|-------|-------------------------|
| Space | Analyze the position    |
| F     | Switch sides            |
| C     | Calibrate again         |
| Q     | Quit                    |

## Tips

- Don't move, scroll or zoom the board after calibrating. If you do, press C.
- Keep your mouse and other windows off the board when you press Space.
- If you change your piece style or board theme, calibrate again.
- A plain 2D theme works best.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `python is not recognized` | Try `py` instead of `python`, or reinstall Python. |
| `No module named ...` | Install the requirements again. |
| `Stockfish not found` | Check that the `stockfish` folder is inside the Chess Vision folder and is extracted, not zipped. |
| Couldn't read the starting position | Open `what_i_saw.png`. It should show only the board. |
| Wrong part of the screen is captured | Use your main monitor, and try 100% display scaling. |

## Limitations

- No 3D or tilted boards
- En passant isn't detected, and castling rights are guessed
- It assumes it's the turn of the player at the bottom

## Fair play

Don't use this in games against other people. It's cheating, it breaks the rules of sites like Chess.com and Lichess, and it can get your account banned.
