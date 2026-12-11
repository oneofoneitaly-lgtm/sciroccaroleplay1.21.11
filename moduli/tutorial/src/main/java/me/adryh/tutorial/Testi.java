package me.adryh.tutorial;

import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.ShadowColor;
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
    record Pagina(boolean scelta, List<String> testo) {}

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
        for (var m : y.getMapList("dialoghi." + id + ".pagine")) {
            @SuppressWarnings("unchecked")
            List<String> testo = (List<String>) m.get("testo");
            out.add(new Pagina(Boolean.TRUE.equals(m.get("scelta")), testo));
        }
        return out;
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

    static Component dialogo(String glifi) {
        return Component.text(glifi).font(DIALOGO).color(NamedTextColor.WHITE).shadowColor(ShadowColor.none());
    }

    Component obiettivo(Tappa t) {
        return Component.text(y.getString("obiettivi." + t.id(), "")).font(OBIETTIVO)
                .color(NamedTextColor.WHITE).shadowColor(ShadowColor.none());
    }

    String titolo(Tappa t) {
        return y.getString("titoli." + t.id(), t.id());
    }
}
