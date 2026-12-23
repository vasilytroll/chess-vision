"""Chess Vision: reads a chess board from your screen and shows Stockfish's move.

For bots, puzzles and reviewing your games. Don't use it against real people.

Keys: SPACE analyze, F flip, C recalibrate, Q quit
"""
import glob
import os
import shutil
import sys

import chess
import chess.engine
import cv2
import mss
import numpy as np

SIZE = 64             # square size used for piece recognition
VIEW = 560            # board size in the app window
PANEL = 84            # height of the text bar under the board
THINK_SECONDS = 1.0
WINDOW = "Chess Vision"
HERE = os.path.dirname(os.path.abspath(__file__))

# colors are BGR
ARROW = (60, 170, 255)
HIGHLIGHT = (70, 215, 255)
BG = (34, 32, 30)
TEXT = (240, 240, 240)
MUTED = (150, 148, 145)


def grab_screen():
    with mss.mss() as sct:
        return np.array(sct.grab(sct.monitors[1]))[:, :, :3].copy()


def select_board():
    """Let the user drag a box around the board. Returns the box and the board image."""
    shot = grab_screen()
    scale = min(1.0, 1280 / shot.shape[1], 720 / shot.shape[0])
    small = cv2.resize(shot, None, fx=scale, fy=scale)

    title = "Drag around the board, then press ENTER"
    box = cv2.selectROI(title, small, showCrosshair=False)
    cv2.destroyWindow(title)
    for _ in range(10):  # let the window actually close
        cv2.waitKey(30)

    x, y, w, h = (int(v / scale) for v in box)
    if w == 0 or h == 0:
        sys.exit("No board selected.")
    # crop from the screenshot taken before the selector window opened
    return (x, y, w, h), shot[y:y + h, x:x + w]


def crop_board(region):
    x, y, w, h = region
    return grab_screen()[y:y + h, x:x + w]


def features(square):
    """Cut the piece out of its square so the square color doesn't matter."""
    m = SIZE // 12
    inner = square[m:-m, m:-m].astype(np.int16)
    edges = np.concatenate([inner[:3].reshape(-1, 3), inner[-3:].reshape(-1, 3),
                            inner[:, :3].reshape(-1, 3), inner[:, -3:].reshape(-1, 3)])
    background = np.median(edges, axis=0)
    mask = (np.abs(inner - background).max(axis=2) > 30).astype(np.uint8) * 255
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # small blobs are coordinate labels and move dots
    big = [c for c in contours if cv2.contourArea(c) > 0.03 * mask.size]
    if not big:
        return None
    filled = np.zeros_like(mask)
    cv2.drawContours(filled, big, -1, 255, cv2.FILLED)
    out = np.full(inner.shape, (255, 0, 255), dtype=np.int16)
    out[filled > 0] = inner[filled > 0]
    return out


def squares(board_img):
    board_img = cv2.resize(board_img, (SIZE * 8, SIZE * 8))
    for row in range(8):
        for col in range(8):
            yield row, col, board_img[row * SIZE:(row + 1) * SIZE, col * SIZE:(col + 1) * SIZE]


def square_index(row, col, white_bottom):
    if white_bottom:
        return chess.square(col, 7 - row)
    return chess.square(7 - col, row)


def calibrate(board_img, white_bottom):
    """Learn the piece set from the starting position."""
    start = chess.Board()
    templates = []
    for row, col, img in squares(board_img):
        piece = start.piece_at(square_index(row, col, white_bottom))
        feat = features(img)
        if (piece is None) != (feat is None):
            return None
        if piece:
            templates.append((piece.symbol(), feat))
    return templates


def read_position(board_img, templates, white_bottom):
    board = chess.Board(None)
    for row, col, img in squares(board_img):
        feat = features(img)
        if feat is None:
            continue
        symbol = min(templates, key=lambda t: np.abs(t[1] - feat).mean())[0]
        board.set_piece_at(square_index(row, col, white_bottom), chess.Piece.from_symbol(symbol))
    return board


def guess_castling(board):
    """Castling history isn't visible, so allow it if king and rook are still home."""
    rights = ""
    for color, rank, letters in ((chess.WHITE, 0, "KQ"), (chess.BLACK, 7, "kq")):
        if board.piece_at(chess.square(4, rank)) != chess.Piece(chess.KING, color):
            continue
        for file, letter in zip((7, 0), letters):
            if board.piece_at(chess.square(file, rank)) == chess.Piece(chess.ROOK, color):
                rights += letter
    board.set_castling_fen(rights or "-")


def square_corner(sq, white_bottom):
    col, row = chess.square_file(sq), 7 - chess.square_rank(sq)
    if not white_bottom:
        col, row = 7 - col, 7 - row
    s = VIEW // 8
    return np.array([col * s, row * s])


def draw_move(img, move, white_bottom):
    """Highlight both squares and draw the arrow. Knights get an L-shaped one."""
    s = VIEW // 8
    start = square_corner(move.from_square, white_bottom)
    end = square_corner(move.to_square, white_bottom)

    glow = img.copy()
    for x, y in (start, end):
        cv2.rectangle(glow, (int(x), int(y)), (int(x) + s - 1, int(y) + s - 1), HIGHLIGHT, -1)
    img = cv2.addWeighted(glow, 0.45, img, 0.55, 0)

    a, b = start + s / 2, end + s / 2
    points = [a, b]
    dx, dy = b - a
    if {abs(int(dx)), abs(int(dy))} == {s, 2 * s}:
        corner = np.array([b[0], a[1]]) if abs(dx) > abs(dy) else np.array([a[0], b[1]])
        points = [a, corner, b]

    direction = (b - points[-2]) / np.linalg.norm(b - points[-2])
    side = np.array([-direction[1], direction[0]])
    neck = b - direction * s * 0.42
    head = np.array([b, neck + side * s * 0.27, neck - side * s * 0.27], dtype=np.int32)

    layer = img.copy()
    shaft = np.array(points[:-1] + [neck], dtype=np.int32)
    cv2.polylines(layer, [shaft], False, ARROW, int(s * 0.17), cv2.LINE_AA)
    cv2.fillConvexPoly(layer, head, ARROW, cv2.LINE_AA)
    return cv2.addWeighted(layer, 0.85, img, 0.15, 0)


def render(board_img, title, subtitle="", move=None, white_bottom=True):
    """Build the window: board on top, text bar underneath."""
    board = cv2.resize(board_img, (VIEW, VIEW), interpolation=cv2.INTER_AREA)
    if move:
        board = draw_move(board, move, white_bottom)
    panel = np.full((PANEL, VIEW, 3), BG, dtype=np.uint8)
    cv2.putText(panel, title, (16, 36), cv2.FONT_HERSHEY_DUPLEX, 0.85, TEXT, 1, cv2.LINE_AA)
    cv2.putText(panel, subtitle, (16, 66), cv2.FONT_HERSHEY_SIMPLEX, 0.5, MUTED, 1, cv2.LINE_AA)
    keys = "SPACE analyze   F flip   C setup   Q quit"
    width = cv2.getTextSize(keys, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)[0][0]
    cv2.putText(panel, keys, (VIEW - width - 12, 66), cv2.FONT_HERSHEY_SIMPLEX, 0.4,
                MUTED, 1, cv2.LINE_AA)
    return np.vstack([board, panel])


def describe_score(score, color):
    score = score.pov(color)
    if score.is_mate():
        n = score.mate()
        return f"Mate in {n}" if n > 0 else f"Getting mated in {-n}"
    return f"Eval {score.score() / 100:+.2f}"


def find_stockfish():
    for path in glob.glob(os.path.join(HERE, "**", "stockfish*"), recursive=True):
        if os.path.isfile(path) and (path.lower().endswith(".exe") or os.access(path, os.X_OK)):
            return path
    return shutil.which("stockfish")


def setup():
    while True:
        input("\nStart a new game so all pieces are on their starting squares, then press ENTER...")
        color = ""
        while color not in ("w", "b"):
            color = input("Which color is at the bottom? (w/b): ").strip().lower()
        white_bottom = color == "w"

        region, img = select_board()
        templates = calibrate(img, white_bottom)
        if templates:
            print("Ready. Click the Chess Vision window and press SPACE on your turn.")
            return region, templates, white_bottom, img

        path = os.path.join(HERE, "what_i_saw.png")
        cv2.imwrite(path, img)
        print("Couldn't read the starting position. Select only the 64 squares.")
        print("The area that was captured is saved in", path)


def main():
    path = find_stockfish()
    if not path:
        sys.exit("Stockfish not found. Unzip it into the same folder as this script.")
    engine = chess.engine.SimpleEngine.popen_uci(path)
    try:
        region, templates, white_bottom, img = setup()
        view = render(img, "Ready", "Press SPACE on your turn")
        while True:
            cv2.imshow(WINDOW, view)
            key = cv2.waitKey(50) & 0xFF
            if key == ord("q"):
                break
            elif key == ord("c"):
                region, templates, white_bottom, img = setup()
                view = render(img, "Ready", "Press SPACE on your turn")
            elif key == ord("f"):
                white_bottom = not white_bottom
                side = "White" if white_bottom else "Black"
                view = render(img, f"Playing {side}", "Press SPACE to analyze")
            elif key == ord(" "):
                img = crop_board(region)
                board = read_position(img, templates, white_bottom)
                board.turn = chess.WHITE if white_bottom else chess.BLACK
                guess_castling(board)

                if not board.is_valid():
                    view = render(img, "Couldn't read the board", "Wait for pieces to stop moving")
                    continue
                if board.is_game_over():
                    view = render(img, "Game over", board.result())
                    continue

                cv2.imshow(WINDOW, render(img, "Thinking..."))
                cv2.waitKey(1)
                result = engine.play(board, chess.engine.Limit(time=THINK_SECONDS),
                                     info=chess.engine.INFO_SCORE)
                move = result.move
                title = (f"{board.san(move)}   {chess.square_name(move.from_square)} to "
                         f"{chess.square_name(move.to_square)}")
                score = result.info.get("score")
                subtitle = describe_score(score, board.turn) if score else ""
                view = render(img, title, subtitle, move, white_bottom)
    finally:
        engine.quit()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
