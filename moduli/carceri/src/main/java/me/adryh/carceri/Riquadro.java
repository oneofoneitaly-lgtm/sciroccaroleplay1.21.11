package me.adryh.carceri;

import net.kyori.adventure.bossbar.BossBar;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.TextComponent;
import net.kyori.adventure.text.format.ShadowColor;
import net.kyori.adventure.text.format.TextColor;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.text.Normalizer;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;

/**
 * Riquadro "in prigione" a destra, a meta' schermo. E' il titolo di una boss bar invisibile, largo zero:
 * si disegna attorno al centro e lo shader del resource pack lo sposta a destra.
 */
final class Riquadro {
    private static final int LARGO = 132;
    // tinte dello shader (colore 253,251,n)
    private static final int BIANCO = 0, ROSSO = 3, GIALLO = 5, AZZURRO = 6, SPENTO = 7;

    private final Map<Character, Integer> larghezze = new HashMap<>();
    private final Map<UUID, BossBar> barre = new HashMap<>();

    Riquadro(JavaPlugin plugin) {
        YamlConfiguration y = YamlConfiguration.loadConfiguration(
                new InputStreamReader(plugin.getResource("prigione.yml"), StandardCharsets.UTF_8));
        ConfigurationSection s = y.getConfigurationSection("larghezze");
        for (String k : s.getKeys(false)) larghezze.put((char) Integer.parseInt(k), s.getInt(k));
    }

    void mostra(Player p, String tempo, double parte, String motivo, String agente) {
        Component testo = disegna(tempo, parte, motivo, agente);
        BossBar b = barre.get(p.getUniqueId());
        if (b == null) {
            b = BossBar.bossBar(testo, 0f, BossBar.Color.PINK, BossBar.Overlay.PROGRESS);
            barre.put(p.getUniqueId(), b);
            p.showBossBar(b);
        } else {
            b.name(testo);
        }
    }

    void togli(Player p) {
        BossBar b = barre.remove(p.getUniqueId());
        if (b != null) p.hideBossBar(b);
    }

    private Component disegna(String tempo, double parte, String motivo, String agente) {
        TextComponent.Builder out = Component.text().shadowColor(ShadowColor.none());
        Penna penna = new Penna(out);
        int sinistra = -LARGO;
        penna.vai(sinistra, "sfondo");
        penna.glifo('', LARGO + 1, "sfondo", BIANCO);

        int lungo = 0;
        for (char c : tempo.toCharArray()) lungo += 2 * larghezze.getOrDefault(c, 6) - 1;
        penna.vai(sinistra + (LARGO - lungo) / 2, "tempo");
        for (char c : tempo.toCharArray()) penna.glifo(c, 2 * larghezze.getOrDefault(c, 6) - 1, "tempo", GIALLO);

        int pieni = (int) Math.round(Math.max(0, Math.min(1, parte)) * 23);
        for (int i = 0; i < 23; i++) {
            penna.vai(sinistra + 9 + i * 5, "barra");
            penna.glifo('', 5, "barra", i < pieni ? ROSSO : SPENTO);
        }
        riga(penna, sinistra + 8, "motivo", motivo, BIANCO);
        riga(penna, sinistra + 8, "agente", agente, AZZURRO);
        penna.vai(0, "agente");              // larghezza totale zero: il centro resta al centro
        penna.scrivi();
        return out.build();
    }

    private void riga(Penna penna, int x, String font, String testo, int tinta) {
        penna.vai(x, font);
        String piano = Normalizer.normalize(testo.toUpperCase(Locale.ITALIAN), Normalizer.Form.NFD);
        int usati = 0;
        for (char c : piano.toCharArray()) {
            Integer w = larghezze.get(c);
            if (w == null) continue;
            if (usati + w > LARGO - 16) break;       // quello che non ci sta si taglia
            usati += w;
            penna.glifo(c, w, font, tinta);
        }
    }

    /** Scrive glifi spostando il cursore con gli spazi del font. */
    private static final class Penna {
        private final TextComponent.Builder out;
        private final StringBuilder buffer = new StringBuilder();
        private String font = "sfondo";
        private int tinta = BIANCO, cursore;

        private Penna(TextComponent.Builder out) {
            this.out = out;
        }

        private void stile(String f, int t) {
            if (f.equals(font) && t == tinta) return;
            scrivi();
            font = f;
            tinta = t;
        }

        void vai(int x, String f) {
            stile(f, tinta);
            int d = x - cursore, base = d < 0 ? 0xF810 : 0xF800;
            for (int resto = Math.abs(d), k = 7; k >= 0; k--) {
                while (resto >= 1 << k) {
                    buffer.append((char) (base + k));
                    resto -= 1 << k;
                }
            }
            cursore = x;
        }

        void glifo(char c, int avanza, String f, int t) {
            stile(f, t);
            buffer.append(c);
            cursore += avanza;
        }

        void scrivi() {
            if (buffer.length() == 0) return;
            out.append(Component.text(buffer.toString(), TextColor.color(253, 251, tinta))
                    .font(Key.key("rp", "prigione_" + font)));
            buffer.setLength(0);
        }
    }
}
