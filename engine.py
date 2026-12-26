"""Küçük bir satranç motoru: negamax + alpha-beta + quiescence.

Değerlendirme (eval) fonksiyonu dışarıdan verilir; böylece aynı arama koduyla
farklı eval'ler birbirine karşı oynatılabilir. Eval, piyon biriminde ve hamle
sırası olan tarafın bakışından bir sayı döndürür.
"""

import functools

import chess
import sympy

from features import FEATURE_NAMES, PIECE_VALUE, extract_features

MATE = 1000
MAX_PLIES = 200   # bu kadar yarım hamlede bitmeyen oyun materyale göre hükme bağlanır


def material_eval(board):
    """Klasik 1-3-3-5-9 materyal sayımı."""
    score = 0
    for piece_type, value in PIECE_VALUE.items():
        score += value * len(board.pieces(piece_type, board.turn))
        score -= value * len(board.pieces(piece_type, not board.turn))
    return score


@functools.lru_cache(maxsize=None)
def get_eval(name):
    """"material" ya da bir formül metni (ör. "d_pawn + 3*d_knight") → eval fonksiyonu."""
    if name == "material":
        return material_eval
    symbols = [sympy.Symbol(n) for n in FEATURE_NAMES]
    formula = sympy.lambdify(symbols, sympy.sympify(name, locals=dict(zip(FEATURE_NAMES, symbols))), "math")
    return lambda board: formula(**extract_features(board))


def ordered(board, moves):
    """Alışları öne al: en değerli taşı en ucuz taşla alan hamle ilk sırada."""
    def score(move):
        victim = board.piece_type_at(move.to_square)
        if victim is None:
            return 0
        return 10 * PIECE_VALUE.get(victim, 0) - PIECE_VALUE.get(board.piece_type_at(move.from_square), 0) + 100
    return sorted(moves, key=score, reverse=True)


def quiesce(board, eval_fn, alpha, beta):
    """Yalnızca alışları arar; böylece eval "sakin" pozisyonlarda çağrılır."""
    best = eval_fn(board)
    if best >= beta:
        return best
    alpha = max(alpha, best)
    for move in ordered(board, board.generate_legal_captures()):
        board.push(move)
        score = -quiesce(board, eval_fn, -beta, -alpha)
        board.pop()
        best = max(best, score)
        alpha = max(alpha, score)
        if alpha >= beta:
            break
    return best


def negamax(board, eval_fn, depth, alpha, beta):
    if board.is_checkmate():
        return -MATE - depth          # erken gelen mat daha değerli
    if board.is_stalemate() or board.is_insufficient_material() or board.is_repetition(2):
        return 0
    if depth == 0:
        return quiesce(board, eval_fn, alpha, beta)
    best = -float("inf")
    for move in ordered(board, board.legal_moves):
        board.push(move)
        score = -negamax(board, eval_fn, depth - 1, -beta, -alpha)
        board.pop()
        best = max(best, score)
        alpha = max(alpha, score)
        if alpha >= beta:
            break
    return best


def best_move(board, eval_fn, depth):
    best, alpha = None, -float("inf")
    for move in ordered(board, board.legal_moves):
        board.push(move)
        score = -negamax(board, eval_fn, depth - 1, -float("inf"), -alpha)
        board.pop()
        if best is None or score > alpha:
            best, alpha = move, score
    return best


def play_game(task):
    """Bir oyun oynatır. task = (beyazın eval'i, siyahın eval'i, başlangıç FEN'i, arama derinliği).

    Sonuç: "1-0", "0-1" ya da "1/2-1/2".
    """
    white, black, fen, depth = task
    evals = {chess.WHITE: get_eval(white), chess.BLACK: get_eval(black)}
    board = chess.Board(fen)
    for _ in range(MAX_PLIES):
        if board.is_game_over(claim_draw=True):
            return board.result(claim_draw=True)
        board.push(best_move(board, evals[board.turn], depth))
    # Hamle sınırı: 3 piyon ve üzeri materyal üstünlüğü galibiyet sayılır.
    white_lead = material_eval(board) if board.turn == chess.WHITE else -material_eval(board)
    return "1-0" if white_lead >= 3 else "0-1" if white_lead <= -3 else "1/2-1/2"
