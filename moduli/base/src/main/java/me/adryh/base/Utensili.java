package me.adryh.base;

import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Gli oggetti utili (modelli 3D del resource pack), usati da market, benzina e droghe. */
public final class Utensili {
    /** id -> {nome, a cosa serve, quanti per casella}. */
    private static final Map<String, String[]> TUTTI = new LinkedHashMap<>();

    static {
        metti("pinze", "pinze", "tagliano le corde di chi e' legato", 1);
        metti("corda", "corda", "destro su un giocatore: lo leghi", 16);
        metti("coltello", "coltello", "taglia le corde e raccoglie le piante", 1);
        metti("tanica_vuota", "tanica vuota", "destro sulla pompa: la riempi", 1);
        metti("tanica_piena", "tanica di benzina", "destro su un veicolo: 20 litri", 1);
        metti("annaffiatoio", "annaffiatoio", "destro su una piantina: la bagni", 1);
        metti("cassetta", "kit riparazione", "destro su un veicolo: ripara il motore", 8);
        metti("semi_erba", "semi di canapa", "destro sulla terra: pianti", 16);
        metti("semi_coca", "semi di coca", "destro sulla terra: pianti", 16);
        metti("semi_funghi", "spore di funghi", "destro sulla terra: pianti", 16);
        metti("raccolto_erba", "cime di canapa", "si lavorano al tavolo", 64);
        metti("raccolto_coca", "foglie di coca", "si lavorano al tavolo", 64);
        metti("raccolto_funghi", "funghi strani", "si lavorano al tavolo", 64);
        metti("bustina_vuota", "bustina vuota", "serve al tavolo da lavoro", 64);
        metti("dose_erba", "bustina di erba", "merce illegale", 16);
        metti("dose_coca", "bustina di polvere", "merce illegale", 16);
        metti("dose_funghi", "bustina di funghi", "merce illegale", 16);
        metti("estintore", "estintore", "destro sul fuoco: lo spegni", 1);
        metti("lancia", "lancia antincendio", "tieni premuto destro sul fuoco", 1);
        metti("canna_pro", "canna da pesca", "la canna del pescatore", 1);
        metti("pesce_sardina", "sardina", "si vende al mercato del pesce", 16);
        metti("pesce_orata", "orata", "si vende al mercato del pesce", 16);
        metti("pesce_tonno", "tonno", "si vende al mercato del pesce", 16);
        metti("pesce_spada", "pesce spada", "si vende al mercato del pesce", 16);
        metti("polpo", "polpo", "si vende al mercato del pesce", 16);
        metti("scarpone", "vecchio scarpone", "non vale niente", 16);
        metti("pacco", "pacco", "da consegnare", 1);
        metti("sacco", "sacco di rifiuti", "portalo alla discarica", 1);
        metti("anello", "anello di fidanzamento", "serve per la proposta", 1);
        metti("fede", "fede nuziale", "serve per sposarsi", 1);
        metti("bouquet", "bouquet", "destro per lanciarlo", 1);
        metti("lettore_doc", "lettore documenti", "destro su una persona: controlli i documenti", 1);
        metti("scheda_voto", "scheda elettorale", "un voto a testa", 1);
        metti("crocchette", "crocchette", "destro: dai da mangiare al tuo animale", 16);
        metti("zaino_piccolo", "zaino", "destro: lo apri (porti 10 kg in piu')", 1);
        metti("zaino_grande", "zaino da montagna", "destro: lo apri (porti 20 kg in piu')", 1);
        metti("gancio_traino", "gancio da traino", "destro su un veicolo: lo traini", 1);
    }

    private Utensili() {}

    private static void metti(String id, String nome, String uso, int pila) {
        TUTTI.put(id, new String[]{nome, uso, String.valueOf(pila)});
    }

    public static String nome(String id) {
        return TUTTI.containsKey(id) ? TUTTI.get(id)[0] : id;
    }

    public static ItemStack di(String id, int quanti) {
        String[] v = TUTTI.get(id);
        ItemStack item = Oggetti.attrezzo(id, Testo.t(v[0], NamedTextColor.WHITE), List.of(Testo.t(v[1], Testo.GRIGIO)));
        ItemMeta m = item.getItemMeta();
        m.setMaxStackSize(Integer.parseInt(v[2]));
        item.setItemMeta(m);
        item.setAmount(Math.max(1, Math.min(quanti, Integer.parseInt(v[2]))));
        return item;
    }
}
