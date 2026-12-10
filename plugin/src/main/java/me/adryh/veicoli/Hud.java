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

/** HUD stile FiveM: glifi del resource pack, ancorati in basso a destra dallo shader del testo. */
final class Hud implements Listener {
    /** Lo shader riconosce questo colore e sposta il testo nell'angolo. */
    private static final TextColor MARCATORE = TextColor.color(254, 253, 252);
    private static final Key FONT = Key.key("veicoli", "hud");
    private static final int LARGHEZZA = 128;
    private static final String[] MARCE = {"N", "R", "1", "2", "3", "4", "5", "6"};

    /** x e larghezza in pixel GUI, primo = carattere dello stato 0. */
    private record Pezzo(int x, int w, int primo) {}

    private final VeicoliPlugin plugin;
    private final NamespacedKey chiaveStile;
    private final Set<UUID> senzaPack = new HashSet<>();
    private final Pezzo spie, giri, margine, cifra, marcia, motore, benzina;

    Hud(VeicoliPlugin plugin) {
        this.plugin = plugin;
        chiaveStile = new NamespacedKey(plugin, "hud_testo");
        YamlConfiguration y = YamlConfiguration.loadConfiguration(
                new InputStreamReader(plugin.getResource("hud.yml"), StandardCharsets.UTF_8));
        spie = pezzo(y, "spie");
        giri = pezzo(y, "giri");
        margine = pezzo(y, "margine");
        cifra = pezzo(y, "cifra");
        marcia = pezzo(y, "marcia");
        motore = pezzo(y, "motore");
        benzina = pezzo(y, "benzina");
    }

    private static Pezzo pezzo(YamlConfiguration y, String nome) {
        ConfigurationSection c = y.getConfigurationSection(nome);
        return new Pezzo(c.getInt("x"), c.getInt("w"), c.getInt("primo"));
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
        boolean avaria = v.salute < 50, riserva = v.benzina <= 20;
        if (!grafica(p)) {
            p.sendActionBar(Component.text(kmh + " km/h  [" + m.marcia() + "]  motore " + (int) Math.ceil(v.salute)
                            + "%  benzina " + (int) Math.ceil(v.benzina) + "%", NamedTextColor.WHITE)
                    .append(Component.text(v.sirena() ? "  SIRENA" : "", NamedTextColor.AQUA))
                    .append(Component.text(v.fisica.drifting ? "  DERAPATA" : "", NamedTextColor.RED)));
            return;
        }
        Riga r = new Riga();
        int flag = (avaria ? 1 : 0) | (riserva ? 2 : 0) | (v.fisica.drifting ? 4 : 0) | (v.sirena() ? 8 : 0);
        r.metti(spie, spie.x(), flag);
        r.metti(giri, giri.x(), (int) Math.round(m.giri() * 18));
        r.metti(margine, margine.x(), 0);
        String n = String.format("%03d", Math.min(999, kmh));
        for (int i = 0; i < 3; i++) {
            boolean spento = i < 2 && Integer.parseInt(n.substring(0, i + 1)) == 0;
            r.metti(cifra, cifra.x() + i * cifra.w(), spento ? 10 : n.charAt(i) - '0');
        }
        r.metti(marcia, marcia.x(), java.util.Arrays.asList(MARCE).indexOf(m.marcia()));
        r.metti(motore, motore.x(), (int) Math.ceil(v.salute / 5));
        r.metti(benzina, benzina.x(), (int) Math.ceil(v.benzina / 5));
        r.vai(LARGHEZZA);
        p.sendActionBar(Component.text(r.testo.toString()).font(FONT).color(MARCATORE).shadowColor(ShadowColor.none()));
    }

    /** Compone i glifi spostando il cursore con gli spazi del font. */
    private static final class Riga {
        private final StringBuilder testo = new StringBuilder();
        private int cursore;

        void vai(int x) {
            int d = x - cursore, base = d < 0 ? 0xF810 : 0xF800;
            int resto = Math.abs(d);
            for (int k = 7; k >= 0; k--) {
                while (resto >= 1 << k) {
                    testo.append((char) (base + k));
                    resto -= 1 << k;
                }
            }
            cursore = x;
        }

        void metti(Pezzo p, int x, int stato) {
            vai(x);
            testo.append((char) (p.primo() + stato));
            cursore = x + p.w() + 1;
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
