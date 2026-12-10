package me.adryh.veicoli;

import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.ShadowColor;
import net.kyori.adventure.text.format.TextColor;
import org.bukkit.NamespacedKey;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerResourcePackStatusEvent;
import org.bukkit.persistence.PersistentDataType;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;
import java.util.Map;
import java.util.List;
import java.util.HashMap;
import java.util.ArrayList;
import net.kyori.adventure.text.TextComponent;

/** HUD nello stile di Scirocca Medievale, in basso a destra (font del resource pack + shader del testo). */
final class Hud implements Listener {
    /** Larghezza virtuale di una riga: tutto e' allineato al bordo destro (come in tools/hud.py). */
    private static final int LARGHEZZA = 200;
    private static final int BIANCO = 0, GRIGIO = 1, VERDE = 2, ROSSO = 3, ARANCIO = 4, GIALLO = 5, AZZURRO = 6, SPENTO = 7;
    private static final int VELOCITA = 0, MARCIA = 1, MOTORE = 2, BENZINA = 3, AVARIA = 4, RISERVA = 5, DERAPATA = 6, SIRENA = 7;

    private record Scritta(String testo, int tinta) {}

    private record Riquadro(int icona, List<Scritta> scritte) {}

    private final VeicoliPlugin plugin;
    private final NamespacedKey chiaveStile;
    private final Set<UUID> senzaPack = new HashSet<>();
    private final Map<Character, Integer> larghezze = new HashMap<>();

    Hud(VeicoliPlugin plugin) {
        this.plugin = plugin;
        chiaveStile = new NamespacedKey(plugin, "hud_testo");
        ConfigurationSection s = YamlConfiguration.loadConfiguration(
                new InputStreamReader(plugin.getResource("hud.yml"), StandardCharsets.UTF_8))
                .getConfigurationSection("larghezze");
        for (String k : s.getKeys(false)) larghezze.put(k.charAt(0), s.getInt(k));
        larghezze.put(' ', 4);
    }

    /** /veicolo hud: ognuno puo' passare alla riga di testo semplice. */
    boolean commuta(Player p) {
        boolean testo = !p.getPersistentDataContainer().has(chiaveStile);
        if (testo) p.getPersistentDataContainer().set(chiaveStile, PersistentDataType.BYTE, (byte) 1);
        else p.getPersistentDataContainer().remove(chiaveStile);
        return !testo;
    }

    private boolean grafica(Player p) {
        return !"testo".equalsIgnoreCase(plugin.getConfig().getString("hud", "grafica"))
                && !senzaPack.contains(p.getUniqueId()) && !p.getPersistentDataContainer().has(chiaveStile);
    }

    void mostra(Player p, Veicolo v, Motore m) {
        int kmh = (int) Math.round(Math.hypot(v.fisica.vx, v.fisica.vz) / Fisica.KMH);
        int salute = (int) Math.ceil(v.salute), benzina = (int) Math.ceil(v.benzina);
        if (!grafica(p)) {
            p.sendActionBar(Component.text(kmh + " km/h  [" + m.marcia() + "]  motore " + salute + "%  benzina " + benzina + "%",
                            NamedTextColor.WHITE)
                    .append(Component.text(v.sirena() ? "  SIRENA" : "", NamedTextColor.AQUA))
                    .append(Component.text(v.fisica.drifting ? "  DERAPATA" : "", NamedTextColor.RED)));
            return;
        }
        String marcia = m.marcia();
        int tintaMarcia = marcia.equals("R") ? ROSSO : marcia.equals("N") ? GIALLO : BIANCO;
        List<Riquadro> spie = new ArrayList<>();
        if (v.salute < 50 || v.freni < 30 || v.gomme < 30 || v.batteria < 20) spie.add(new Riquadro(AVARIA, List.of(new Scritta("AVARIA", ROSSO))));
        if (v.benzina <= 20) spie.add(new Riquadro(RISERVA, List.of(new Scritta("RISERVA", GIALLO))));
        if (v.fisica.drifting) spie.add(new Riquadro(DERAPATA, List.of(new Scritta("DERAPATA", ARANCIO))));
        if (v.sirena()) spie.add(new Riquadro(SIRENA, List.of(new Scritta("SIRENA", AZZURRO))));

        // dal basso verso l'alto: ogni riga ha il suo font (altezza diversa sullo schermo)
        TextComponent.Builder testo = Component.text().shadowColor(ShadowColor.none());
        riga(testo, 0, List.of(barra(BENZINA, benzina, AZZURRO)));
        riga(testo, 1, List.of(barra(MOTORE, salute, VERDE)));
        riga(testo, 2, List.of(new Riquadro(VELOCITA, List.of(new Scritta(String.valueOf(kmh), BIANCO), new Scritta(" KM/H", GRIGIO))),
                new Riquadro(MARCIA, List.of(new Scritta(marcia, tintaMarcia)))));
        if (!spie.isEmpty()) riga(testo, 3, spie);
        p.sendActionBar(testo.build());
    }

    private static Riquadro barra(int icona, int valore, int colore) {
        int piene = (valore + 9) / 10;
        int tinta = valore <= 20 ? ROSSO : valore < 50 ? ARANCIO : colore;
        return new Riquadro(icona, List.of(new Scritta("=".repeat(piene), tinta), new Scritta("=".repeat(10 - piene), SPENTO),
                new Scritta(" " + valore + "%", valore > 20 ? BIANCO : ROSSO)));
    }

    /** Larghezza in pixel di un riquadro: bordo, icona, spazio, testo, bordo. */
    private int larghezza(Riquadro q) {
        int n = -1;
        for (Scritta s : q.scritte()) for (char c : s.testo().toCharArray()) n += larghezze.get(c);
        return 22 + n;
    }

    /** Aggiunge una riga allineata a destra; parte e finisce col cursore a zero. */
    private void riga(TextComponent.Builder testo, int numero, List<Riquadro> riquadri) {
        int totale = (riquadri.size() - 1) * 3;
        for (Riquadro q : riquadri) totale += larghezza(q);
        Key font = Key.key("veicoli", "hud_" + numero);
        Penna penna = new Penna(testo, font);
        int x = LARGHEZZA - totale;
        for (Riquadro q : riquadri) {
            int lungo = larghezza(q);
            penna.vai(x);
            penna.glifo('\ue100', 3);
            for (int resto = lungo - 6, k = 7; k >= 0; k--) {
                while (resto >= 1 << k) {
                    penna.glifo((char) (0xE110 + k), 1 << k);
                    resto -= 1 << k;
                }
            }
            penna.glifo('\ue101', 3);
            penna.vai(x + 3);
            penna.glifo((char) (0xE120 + q.icona()), 11);
            penna.vai(x + 18);
            for (Scritta s : q.scritte()) {
                penna.tinta(s.tinta());
                for (char c : s.testo().toCharArray()) {
                    penna.buffer.append(c);
                    penna.cursore += larghezze.get(c);
                }
            }
            penna.tinta(BIANCO);
            x += lungo + 3;
        }
        penna.vai(0);
        penna.scrivi();
    }

    /** Compone i glifi di una riga spostando il cursore con gli spazi del font. */
    private static final class Penna {
        private final TextComponent.Builder testo;
        private final Key font;
        private final StringBuilder buffer = new StringBuilder();
        private int cursore, tinta;

        private Penna(TextComponent.Builder testo, Key font) {
            this.testo = testo;
            this.font = font;
        }

        void vai(int x) {
            int d = x - cursore, base = d < 0 ? 0xF810 : 0xF800;
            int resto = Math.abs(d);
            for (int k = 7; k >= 0; k--) {
                while (resto >= 1 << k) {
                    buffer.append((char) (base + k));
                    resto -= 1 << k;
                }
            }
            cursore = x;
        }

        /** Disegna un glifo largo "largo": il gioco avanza di 1 pixel in piu', che si recupera. */
        void glifo(char c, int largo) {
            buffer.append(c).append((char) 0xF810);
            cursore += largo;
        }

        void tinta(int nuova) {
            if (nuova == tinta) return;
            scrivi();
            tinta = nuova;
        }

        void scrivi() {
            if (buffer.isEmpty()) return;
            // il colore (253, 254, n) dice allo shader di ancorare il testo e di colorarlo con la tinta n
            testo.append(Component.text(buffer.toString()).font(font).color(TextColor.color(253, 254, tinta)));
            buffer.setLength(0);
        }
    }

    @EventHandler
    public void onPack(PlayerResourcePackStatusEvent e) {
        if (!e.getID().equals(UUID.nameUUIDFromBytes("veicoli".getBytes(StandardCharsets.UTF_8)))) return;
        switch (e.getStatus()) {
            case DECLINED, FAILED_DOWNLOAD, FAILED_RELOAD, INVALID_URL -> senzaPack.add(e.getPlayer().getUniqueId());
            case SUCCESSFULLY_LOADED -> senzaPack.remove(e.getPlayer().getUniqueId());
            default -> {
            }
        }
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        senzaPack.remove(e.getPlayer().getUniqueId());
    }
}
