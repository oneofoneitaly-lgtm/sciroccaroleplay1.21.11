package me.adryh.tutorial;

import java.util.Locale;

/** Le tappe del percorso, nell'ordine in cui si fanno. */
enum Tappa {
    VOLO, DOCUMENTI, CIBO, DOGANA, SCANNER, CARABINIERI, TURISTA, BUSINESS, INFORMATORE, USCITA;

    String id() {
        return name().toLowerCase(Locale.ROOT);
    }

    static Tappa di(String s) {
        for (Tappa t : values()) if (t.id().equalsIgnoreCase(s)) return t;
        return null;
    }
}
