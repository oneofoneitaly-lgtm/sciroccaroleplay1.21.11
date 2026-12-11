"""Disposizione dei menu nuovi (la legge server_pack prima di disegnare gli sfondi)."""
SCHEDE = {
    # nome: (righe, riquadri: zona, riga, colonna, alto, largo; caselle libere)
    "ticket": (6, [("giocatore", 0, 0, 3, 3), ("bug", 0, 3, 3, 3), ("soldi", 0, 6, 3, 3), ("bloccato", 3, 0, 3, 3),
                   ("domanda", 3, 3, 3, 3), ("altro", 3, 6, 3, 3)], []),
    "ticket_mio": (4, [("rispondi", 1, 1, 3, 3), ("chiudi", 1, 5, 3, 3)], [4]),
    "ticket_staff": (5, [("prendi", 1, 0, 2, 4), ("rispondi", 1, 5, 2, 4), ("tp", 3, 0, 2, 4), ("chiudi", 3, 5, 2, 4)], [4]),
    "hotel": (4, [("ora", 1, 0, 3, 3), ("treore", 1, 3, 3, 3), ("giorno", 1, 6, 3, 3)], [4]),
    "hotel_mia": (4, [("prolunga", 1, 0, 3, 3), ("chiave", 1, 3, 3, 3), ("lascia", 1, 6, 3, 3)], [4]),
    "spaccio": (3, [("compra", 0, 0, 3, 3), ("vendi", 0, 6, 3, 3)], [13]),
}


def zona(r0, c0, h, w):
    return [r * 9 + c for r in range(r0, r0 + h) for c in range(c0, c0 + w)]


MENU = {nome: dict(righe=righe, centro=libere or [4], **{z: zona(r, c, h, w) for z, r, c, h, w in riquadri})
        for nome, (righe, riquadri, libere) in SCHEDE.items()}
