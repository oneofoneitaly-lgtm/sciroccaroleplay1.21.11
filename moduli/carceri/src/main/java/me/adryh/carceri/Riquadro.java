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
 * Riquadri "in prigione" a destra, a meta' schermo, uguali a quelli della HUD del server.
 * Sono il titolo di una boss bar invisibile, largo zero: lo shader del resource pack li sposta a destra.
 */
final class Riquadro {
    // tinte dello shader (colore 253,251,n)
    private static final int BIANCO = 0, GRIGIO = 1, ROSSO = 3, GIALLO = 5, AZZURRO = 6, SPENTO = 7;
    private static final int TESTO_MASSIMO = 130;

    private record Scritta(String testo, int tinta) {}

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
        int tacche = (int) Math.ceil(Math.max(0, Math.min(1, parte)) * 10);
        Scritta[][] righe = {
                {new Scritta("IN PRIGIONE", ROSSO)},
                {new Scritta("=".repeat(tacche), tacche <= 2 ? GIALLO : ROSSO),
                        new Scritta("=".repeat(10 - tacche), SPENTO), new Scritta(" " + tempo, BIANCO)},
                {new Scritta("MOTIVO ", GRIGIO), new Scritta(scrivibile(motivo), BIANCO)},
                {new Scritta("AGENTE ", GRIGIO), new Scritta(scrivibile(agente), AZZURRO)}};
        int largo = 0;                       // tutti i riquadri lunghi quanto il piu' lungo
        for (Scritta[] riga : righe) largo = Math.max(largo, contenuto(riga));
        for (int i = 0; i < righe.length; i++) riquadro(penna, i, i, largo, righe[i]);
        penna.vai(0, 3);                     // larghezza totale zero: il centro resta al centro
        penna.scrivi();
        return out.build();
    }

    /** bordo, icona, spazio, testo, bordo: allineato col bordo destro. */
    private void riquadro(Penna penna, int riga, int icona, int largo, Scritta... scritte) {
        int lungo = 22 + largo, x = -lungo;
        penna.vai(x, riga);
        penna.sfondo('\uE100', 3, riga);
        for (int resto = lungo - 6, k = 7; k >= 0; k--) {
            while (resto >= 1 << k) {
                penna.sfondo((char) (0xE110 + k), 1 << k, riga);
                resto -= 1 << k;
            }
        }
        penna.sfondo('\uE101', 3, riga);
        penna.vai(x + 3, riga);
        penna.sfondo((char) (0xE120 + icona), 11, riga);
        penna.vai(x + 18, riga);
        for (Scritta s : scritte) {
            for (char c : s.testo().toCharArray()) penna.metti(c, larghezze.getOrDefault(c, 0), riga, s.tinta());
        }
    }

    private int contenuto(Scritta[] scritte) {
        int n = -1;
        for (Scritta s : scritte) n += lunghezza(s.testo());
        return n;
    }

    private int lunghezza(String t) {
        int n = 0;
        for (char c : t.toCharArray()) n += larghezze.getOrDefault(c, 0);
        return n;
    }

    /** Solo i caratteri che il font ha; quello che non ci sta si taglia. */
    private String scrivibile(String t) {
        String piano = Normalizer.normalize(t.toUpperCase(Locale.ITALIAN), Normalizer.Form.NFD);
        StringBuilder out = new StringBuilder();
        for (char c : piano.toCharArray()) {
            if (c == '=' || !larghezze.containsKey(c)) continue;
            if (lunghezza(out.toString()) + larghezze.get(c) > TESTO_MASSIMO) break;
            out.append(c);
        }
        return out.toString();
    }

    /** Scrive glifi spostando il cursore con gli spazi del font. */
    private static final class Penna {
        private final TextComponent.Builder out;
        private final StringBuilder buffer = new StringBuilder();
        private int riga, tinta = BIANCO, cursore;

        private Penna(TextComponent.Builder out) {
            this.out = out;
        }

        private void stile(int r, int t) {
            if (r == riga && t == tinta) return;
            scrivi();
            riga = r;
            tinta = t;
        }

        void vai(int x, int r) {
            stile(r, tinta);
            int d = x - cursore, base = d < 0 ? 0xF810 : 0xF800;
            for (int resto = Math.abs(d), k = 7; k >= 0; k--) {
                while (resto >= 1 << k) {
                    buffer.append((char) (base + k));
                    resto -= 1 << k;
                }
            }
            cursore = x;
        }

        void metti(char c, int avanza, int r, int t) {
            stile(r, t);
            buffer.append(c);
            cursore += avanza;
        }

        /** Un pezzo di riquadro: il gioco avanza di 1 pixel in piu', che si recupera. */
        void sfondo(char c, int largo, int r) {
            metti(c, largo, r, BIANCO);
            buffer.append((char) 0xF810);
        }

        void scrivi() {
            if (buffer.length() == 0) return;
            out.append(Component.text(buffer.toString(), TextColor.color(253, 251, tinta))
                    .font(Key.key("rp", "prigione_" + riga)));
            buffer.setLength(0);
        }
    }
}
