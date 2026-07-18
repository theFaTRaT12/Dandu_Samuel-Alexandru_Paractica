import chess
import botEyesAndHand as bot
import random


PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 10
}

def Evaluate(board):
    if board.is_checkmate():
        return -9999 if board.turn == chess.WHITE else 9999
    if board.is_stalemate() or board.is_insufficient_material():
        return 0
    
    score = 0
    for piece_type, value in PIECE_VALUES.items():
        score += value * len(board.pieces(piece_type, chess.WHITE))
        score -= value * len(board.pieces(piece_type, chess.BLACK))
    return score

def Minimax(board, depth, alfa, beta, maxim):
    if depth == 0 or board.is_game_over():
        return Evaluate(board)

    if maxim:
        best = -float('inf')
        for move in board.legal_moves:
            board.push(move)
            score = Minimax(board, depth - 1, alfa, beta, False)
            board.pop()
            best = max(best, score)
            alfa = max(alfa, best)
            if beta <= alfa:
                break
        return best
    else:
        best = float('inf')
        for move in board.legal_moves:
            board.push(move)
            score = Minimax(board, depth - 1, alfa, beta, True)
            board.pop()
            best = min(best, score)
            beta = min(beta, best)
            if beta <= alfa:
                break
        return best

def FindBestMove(board, depth, visited=None):
    if visited is None:
        visited = set()

    maxRoot = board.turn == chess.WHITE
    alfa, beta = -float('inf'), float('inf')
    scoredMoves = []

    for move in board.legal_moves:
        board.push(move)
        score = Minimax(board, depth - 1, alfa, beta, not maxRoot)

        if board.board_fen() in visited:
            score += -0.5 if maxRoot else 0.5
        
        board.pop()
        scoredMoves.append((move, score))

    bestScore = max(s for _, s in scoredMoves) if maxRoot else min(s for _, s in scoredMoves)
    tiedMoves = [m for m, s in scoredMoves if s == bestScore]

    chosen = random.choice(tiedMoves)

    return chosen, bestScore

def FindMatchingMove(board, targetPlacement):
    for move in board.legal_moves:
        candidate = board.copy()
        candidate.push(move)
        if candidate.board_fen() == targetPlacement:
            return move
    return None

def main():
    state = bot.GetState()

    orientation = bot.DetectOrientation(state)
    turn = 'w' if orientation == 'white_bottom' else 'b'
    fenString = bot.StateToFEN(state, orientation, turn)

    board = chess.Board(fenString)

    print(board)
    print(board.outcome())

    move, score = FindBestMove(board, 5)
    print()
    print("Best move is:", board.san(move), "| score:", score)

    return move.uci()


if __name__ == "__main__":
    main()
