"""Bir satranç pozisyonunu sayısal özelliklere çevirir.

Bütün özellikler hamle sırası olan tarafın ("biz") bakışındandır.
"d_" ile başlayanlar "biz - rakip" farkıdır; pozitif değer bizim lehimizedir.
"""

import chess

PIECE_VALUE = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}
CENTER = [chess.D4, chess.E4, chess.D5, chess.E5]


def _front_mask(square, color):
    """Bir piyonun önünde kalan, kendi ve komşu dikeylerindeki kareler."""
    file, rank = chess.square_file(square), chess.square_rank(square)
    ranks = range(rank + 1, 8) if color == chess.WHITE else range(0, rank)
    files = [f for f in (file - 1, file, file + 1) if 0 <= f <= 7]
    return sum(chess.BB_SQUARES[chess.square(f, r)] for f in files for r in ranks)


# FRONT[renk][kare]: bu maskede rakip piyon yoksa piyon "geçer piyon"dur.
FRONT = {color: [_front_mask(sq, color) for sq in chess.SQUARES] for color in (chess.WHITE, chess.BLACK)}


def side_features(board, color):
    """Tek bir tarafın ham sayıları."""
    enemy = not color
    own = board.occupied_co[color]
    pawns = board.pawns & own
    enemy_pawns = board.pawns & board.occupied_co[enemy]
    pawn_files = [chess.square_file(sq) for sq in chess.scan_forward(pawns)]

    f = {
        "pawn": chess.popcount(pawns),
        "knight": chess.popcount(board.knights & own),
        "bishop": chess.popcount(board.bishops & own),
        "rook": chess.popcount(board.rooks & own),
        "queen": chess.popcount(board.queens & own),
    }
    f["bishop_pair"] = int(f["bishop"] >= 2)

    # Hareketlilik: at, fil, kale ve vezirin gidebildiği (kendi taşıyla dolu olmayan) kareler.
    f["mobility"] = sum(
        chess.popcount(board.attacks_mask(sq) & ~own)
        for sq in chess.scan_forward((board.knights | board.bishops | board.rooks | board.queens) & own)
    )

    # Piyon yapısı.
    f["doubled"] = len(pawn_files) - len(set(pawn_files))
    f["isolated"] = sum(1 for file in pawn_files if file - 1 not in pawn_files and file + 1 not in pawn_files)
    f["passed_rank"] = 0   # geçer piyonların ne kadar ilerlediği (2. yatay = 1 ... 7. yatay = 6)
    for sq in chess.scan_forward(pawns):
        if not FRONT[color][sq] & enemy_pawns:
            rank = chess.square_rank(sq)
            f["passed_rank"] += rank if color == chess.WHITE else 7 - rank

    # Şah güvenliği: şaha bitişik kendi piyonlarımız ve rakip şahın çevresine saldıran taşlarımız.
    f["king_shield"] = chess.popcount(chess.BB_KING_ATTACKS[board.king(color)] & pawns)
    attackers = 0
    for sq in chess.scan_forward(chess.BB_KING_ATTACKS[board.king(enemy)]):
        attackers |= board.attackers_mask(color, sq)
    f["king_attackers"] = chess.popcount(attackers)

    # Kendi piyonumuzun olmadığı dikeydeki kaleler ve merkez karelerine saldırı sayısı.
    f["rook_open"] = sum(1 for sq in chess.scan_forward(board.rooks & own) if chess.square_file(sq) not in pawn_files)
    f["center"] = sum(chess.popcount(board.attackers_mask(color, sq)) for sq in CENTER)

    # Asılı taşlar: saldırı altında olup savunulmayan taşlarımızın toplam değeri.
    f["hanging"] = sum(
        PIECE_VALUE[board.piece_type_at(sq)]
        for sq in chess.scan_forward(own & ~board.kings)
        if board.is_attacked_by(enemy, sq) and not board.is_attacked_by(color, sq)
    )
    return f


DIFF_FEATURES = [
    "pawn", "knight", "bishop", "rook", "queen", "bishop_pair", "mobility",
    "doubled", "isolated", "passed_rank", "king_shield", "king_attackers", "rook_open", "center",
]
FEATURE_NAMES = ["d_" + name for name in DIFF_FEATURES] + ["hang_us", "hang_them", "phase"]

FEATURE_DOC = {
    "d_pawn": "piyon sayısı farkı",
    "d_knight": "at sayısı farkı",
    "d_bishop": "fil sayısı farkı",
    "d_rook": "kale sayısı farkı",
    "d_queen": "vezir sayısı farkı",
    "d_bishop_pair": "fil çifti farkı",
    "d_mobility": "hareketlilik farkı (at, fil, kale, vezirin gidebildiği kareler)",
    "d_doubled": "çift piyon farkı",
    "d_isolated": "izole piyon farkı",
    "d_passed_rank": "geçer piyonların ilerleme toplamı farkı",
    "d_king_shield": "şaha bitişik piyon sayısı farkı",
    "d_king_attackers": "rakip şahın çevresine saldıran taş sayısı farkı",
    "d_rook_open": "açık/yarı açık dikeydeki kale farkı",
    "d_center": "merkez karelerine (d4, e4, d5, e5) saldırı sayısı farkı",
    "hang_us": "asılı taşlarımızın toplam değeri",
    "hang_them": "rakibin asılı taşlarının toplam değeri",
    "phase": "oyun evresi: 1 = bütün taşlar tahtada, 0 = yalnızca şah ve piyonlar",
}


def extract_features(board):
    """Pozisyonun özellikleri: {ad: değer}, hamle sırası olan tarafın bakışından."""
    us = side_features(board, board.turn)
    them = side_features(board, not board.turn)
    features = {"d_" + name: us[name] - them[name] for name in DIFF_FEATURES}
    features["hang_us"] = us["hanging"]
    features["hang_them"] = them["hanging"]
    heavy = sum(
        weight * (us[piece] + them[piece])
        for piece, weight in (("knight", 1), ("bishop", 1), ("rook", 2), ("queen", 4))
    )
    features["phase"] = min(1.0, heavy / 24)
    return features
