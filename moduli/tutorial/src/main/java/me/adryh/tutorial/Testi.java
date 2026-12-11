package me.adryh.tutorial;

import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.ShadowColor;
import net.kyori.adventure.text.format.TextColor;
import org.bukkit.configuration.file.YamlConfiguration;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/** Le schermate dei dialoghi e degli obiettivi, gia' disegnate nel resource pack (dialoghi.yml). */
final class Testi {
    /** testo[0] normale oppure con SI acceso, testo[1] con NO acceso. */
    record Pagina(String chi, boolean scelta, List<String> righe, List<String> colori) {
        int lettere() {
            return righe.stream().mapToInt(String::length).sum();
        }
    }

    private static final Key DIALOGO = Key.key("rp", "dialogo"), OBIETTIVO = Key.key("rp", "obiettivo"),
            GUIDA = Key.key("rp", "guida");
    private final YamlConfiguration y;

    Testi(TutorialPlugin plugin) {
        y = YamlConfiguration.loadConfiguration(
                new InputStreamReader(plugin.getResource("dialoghi.yml"), StandardCharsets.UTF_8));
    }

    String nome(String chi) {
        return y.getString("personaggi." + chi + ".nome", chi);
    }

    boolean personaggio(String chi) {
        return y.isSet("personaggi." + chi);
    }

    List<String> personaggi() {
        return new ArrayList<>(y.getConfigurationSection("personaggi").getKeys(false));
    }

    List<Pagina> pagine(String id) {
        List<Pagina> out = new ArrayList<>();
        String chi = y.getString("dialoghi." + id + ".chi", id);
        for (var m : y.getMapList("dialoghi." + id + ".pagine")) {
            out.add(new Pagina(chi, Boolean.TRUE.equals(m.get("scelta")), stringhe(m.get("righe")), stringhe(m.get("colori"))));
        }
        return out;
    }

    private static List<String> stringhe(Object o) {
        return ((List<?>) o).stream().map(String::valueOf).toList();
    }

    private static String spazio(int n) {
        StringBuilder out = new StringBuilder();
        for (int k = 0; k < 8; k++) if ((Math.abs(n) >> k & 1) != 0) out.append((char) ((n >= 0 ? 0xF800 : 0xF810) + k));
        return out.toString();
    }

    /** "Dove andare": riquadro come quelli della HUD con la freccia di direzione e la scritta. */
    Component guida(int direzione, String testo) {
        StringBuilder piano = new StringBuilder();
        int largo = 0;
        for (char c : Normalizer.normalize(testo.toUpperCase(Locale.ITALIAN), Normalizer.Form.NFD).toCharArray()) {
            int w = y.getInt("guida." + (int) c, 0);
            if (w == 0) continue;
            piano.append(c);
            largo += c == ' ' ? 4 : w + 1;
        }
        int lungo = 3 + 11 + 4 + largo + 3;
        StringBuilder out = new StringBuilder().append('\uE100').append('\uF810');   // il gioco aggiunge 1 pixel
        for (int resto = lungo - 6, k = 7; k >= 0; k--) {
            while (resto >= 1 << k) {
                out.append((char) (0xE110 + k)).append('\uF810');
                resto -= 1 << k;
            }
        }
        out.append('\uE101').append('\uF810').append(spazio(3 - lungo))
                .append((char) (0xE120 + direzione)).append(spazio(18 - 3 - 12))
                .append(piano).append(spazio(lungo - 18 - largo));
        return Component.text(out.toString()).font(GUIDA).color(NamedTextColor.WHITE).shadowColor(ShadowColor.none());
    }

    private static TextColor tinta(char c) {
        return switch (c) {
            case 'o' -> TextColor.color(0xFFAA3C);
            case 'g' -> TextColor.color(0x5CE06A);
            default -> TextColor.color(0xF2F2F4);
        };
    }

    private static Component pezzo(String testo, TextColor colore) {
        return Component.text(testo, colore);
    }

    /**
     * Il riquadro con le prime {@code mostrate} lettere: nome in alto a sinistra e, a testo finito,
     * il triangolino per andare avanti oppure le risposte in alto a destra.
     */
    Component dialogo(Pagina pag, int mostrate, int scelta) {
        int largo = y.getInt("composizione.largo"), margine = y.getInt("composizione.margine");
        int cella = y.getInt("composizione.cella");
        String caratteri = y.getString("composizione.caratteri", "");
        List<Integer> passi = y.getIntegerList("composizione.passi");
        var out = Component.text().font(DIALOGO).color(NamedTextColor.WHITE).shadowColor(ShadowColor.none());
        out.append(pezzo(y.getString("composizione.targhette." + pag.chi(), "")
                + y.getString("composizione.scatola", "") + spazio(margine - largo), NamedTextColor.WHITE));
        int resto = mostrate;
        for (int riga = 0; riga < pag.righe().size() && resto > 0; riga++) {
            String testo = pag.righe().get(riga), colori = pag.colori().get(riga);
            int n = Math.min(resto, testo.length()), disegnato = 0;
            resto -= n;
            StringBuilder tratto = new StringBuilder();
            char colore = 'w';
            for (int i = 0; i < n; i++) {
                if (colori.charAt(i) != colore) {
                    out.append(pezzo(tratto.toString(), tinta(colore)));
                    tratto.setLength(0);
                    colore = colori.charAt(i);
                }
                int k = caratteri.indexOf(testo.charAt(i));
                if (k < 0) {
                    tratto.append(' ');
                    disegnato += 4;
                } else {
                    tratto.append((char) (0xE800 + riga * 0x100 + k)).append(spazio(passi.get(k) - cella));
                    disegnato += passi.get(k);
                }
            }
            out.append(pezzo(tratto.toString(), tinta(colore)));
            out.append(pezzo(spazio(-disegnato), NamedTextColor.WHITE));
        }
        StringBuilder fine = new StringBuilder().append(spazio(largo - margine));
        if (mostrate >= pag.lettere()) {
            if (pag.scelta()) {
                int w = y.getInt("composizione.scelta");
                fine.append(spazio(-w)).append(y.getStringList("composizione.scelte").get(scelta));
            } else {
                fine.append(spazio(-13)).append(y.getString("composizione.continua", "")).append(spazio(6));
            }
        }
        out.append(pezzo(fine.toString(), NamedTextColor.WHITE));
        return out.build();
    }

    Component obiettivo(Tappa t) {
        return Component.text(y.getString("obiettivi." + t.id(), "")).font(OBIETTIVO)
                .color(NamedTextColor.WHITE).shadowColor(ShadowColor.none());
    }

    String titolo(Tappa t) {
        return y.getString("titoli." + t.id(), t.id());
    }
}
