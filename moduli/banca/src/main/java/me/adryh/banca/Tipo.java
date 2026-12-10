package me.adryh.banca;

import net.kyori.adventure.text.format.TextColor;

/** I conti che la banca apre, ognuno con la sua carta e il suo prezzo (config "conti"). */
enum Tipo {
    BASE("base", "carta", 0x3FC1FF, 50),
    PLUS("plus", "carta_plus", 0x2FD6B4, 250),
    GOLD("gold", "carta_gold", 0xFFD23F, 1000),
    PLATINO("platino", "carta_platino", 0xD5DCE8, 5000);

    final String id, modello;
    final TextColor colore;
    final int prezzo;

    Tipo(String id, String modello, int colore, int prezzo) {
        this.id = id;
        this.modello = modello;
        this.colore = TextColor.color(colore);
        this.prezzo = prezzo;
    }

    static Tipo da(String id) {
        for (Tipo t : values()) {
            if (t.id.equals(id)) return t;
        }
        return BASE;
    }
}
