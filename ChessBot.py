import botEyesAndHand as eyes
import botBrain as brain
import pyautogui as gui
import chess
import time

POLL_INTERVAL = 1.0
SEARCH_DEPTH = 5

def PlayMyMove(board, orientation, centers, visited):
    move, score = brain.FindBestMove(board, SEARCH_DEPTH, visited)
    print(board.san(move), " score:", score)

    board.push(move)
    visited.add(board.board_fen())

    uci = move.uci()
    sx, sy = eyes.GetSquareFromCoord(centers, uci[:2], orientation)
    ex, ey = eyes.GetSquareFromCoord(centers, uci[2:4], orientation)

    gui.click(sx, sy)
    time.sleep(0.1)
    gui.click(ex, ey)

def WaitForOpponentMove(board, orientation, visited):
    lastFen = board.board_fen()

    while True:
        time.sleep(POLL_INTERVAL)
        change, newFen = eyes.CheckIfOppMoved(lastFen, orientation)

        if not change:
            continue

        move = brain.FindMatchingMove(board, newFen)
        if move is not None:
            board.push(move)
            visited.add(board.board_fen())
            return

def main():
    state = eyes.GetState()
    orientation = eyes.DetectOrientation(state)
    myColor = chess.WHITE if orientation == 'white_bottom' else chess.BLACK
    print("Playing asa: ", "white" if myColor == chess.WHITE else "black")

    board = chess.Board()
    visited = {board.board_fen()}
    centers = eyes.GetSquareCenter(eyes.boardRegion)

    while not board.is_game_over():
        if board.turn == myColor:
            PlayMyMove(board, orientation, centers, visited)
        else:
            WaitForOpponentMove(board, orientation, visited)

    print("Game over:", board.outcome())


if __name__ == "__main__":
    main()
