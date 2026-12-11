package me.adryh.tutorial;

import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.ShadowColor;
import org.bukkit.configuration.file.YamlConfiguration;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

/** Le schermate dei dialoghi e degli obiettivi, gia' disegnate nel resource pack (dialoghi.yml). */
final class Testi {
    /** testo[0] normale oppure con SI acceso, testo[1] con NO acceso. */
    record Pagina(boolean scelta, List<String> testo) {}

    private static final Key DIALOGO = Key.key("rp", "dialogo"), OBIETTIVO = Key.key("rp", "obiettivo");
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
