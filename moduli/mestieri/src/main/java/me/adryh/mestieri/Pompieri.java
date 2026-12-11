package me.adryh.mestieri;

import me.adryh.base.Esposti;
import me.adryh.base.Oggetti;
import me.adryh.base.Riquadri;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import me.adryh.base.Utensili;
import org.bukkit.Location;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.util.Vector;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;

/** Incendi che si spengono con estintore o lancia. Non bruciano i blocchi. */
final class Pompieri implements Listener {
    private static final class Fuoco {
        Location l;
        double forza = 100;
        ItemDisplay disegno;
        final Set<UUID> hanno = new HashSet<>();
    }

    private final MestieriPlugin plugin;
    private final List<Fuoco> fuochi = new ArrayList<>();
    private final Map<UUID, Long> ultimoGetto = new HashMap<>();
    private long prossimo;
    private int giri;

    Pompieri(MestieriPlugin plugin) {
        this.plugin = plugin;
        prossimo = System.currentTimeMillis() + intervallo();
    }

    private long intervallo() {
        return Math.max(1, plugin.getConfig().getInt("pompieri.ogni-minuti", 15)) * 60_000L;
    }

    private List<Player> inServizio() {
        List<Player> out = new ArrayList<>();
        for (Player p : plugin.getServer().getOnlinePlayers()) {
            if (plugin.base.fa(p, "pompiere")) out.add(p);
        }
        return out;
    }

    /** Un focolaio a caso, null se non ce ne sono. */
    private Location focolaio() {
        List<String> posti = plugin.punti.tutti().stream()
                .filter(id -> "focolaio".equals(plugin.punti.dati(id).getString("tipo"))).toList();
        if (posti.isEmpty()) return null;
        return plugin.punti.dove(posti.get(ThreadLocalRandom.current().nextInt(posti.size())));
    }

    /** /pompieri incendio: dove si guarda, altrimenti su un focolaio. */
    void comando(Player p) {
        var blocco = p.getTargetBlockExact(20);
        Location l = blocco != null ? blocco.getLocation().add(0.5, 1, 0.5) : focolaio();
        if (l == null) {
            p.sendMessage(Testo.msg("guarda un blocco o piazza un focolaio", Testo.ROSSO));
            return;
        }
        accendi(l);
        p.sendMessage(Testo.msg("incendio acceso", Testo.ARANCIO));
    }

    private void accendi(Location l) {
        if (fuochi.size() >= 5) return;
        Fuoco f = new Fuoco();
        f.l = l.clone();
        f.l.setYaw(0);
        fuochi.add(f);
        for (Player p : inServizio()) {
            p.sendMessage(Testo.msg("allarme incendio! " + Esposti.verso(p.getLocation(), f.l), Testo.ROSSO));
            p.playSound(p.getLocation(), Sound.BLOCK_BELL_USE, 1f, 0.8f);
        }
    }

    void giro() {
        giri++;
        long ora = System.currentTimeMillis();
        if (ora >= prossimo) {
            prossimo = ora + intervallo();
            Location l = inServizio().isEmpty() ? null : focolaio();
            if (l != null) accendi(l);
        }
        for (Fuoco f : fuochi) disegna(f);
        for (Player p : inServizio()) {
            Fuoco vicino = null;
            double d = Double.MAX_VALUE;
            for (Fuoco f : fuochi) {
                if (f.l.getWorld().equals(p.getWorld()) && f.l.distanceSquared(p.getLocation()) < d) {
                    d = f.l.distanceSquared(p.getLocation());
                    vicino = f;
                }
            }
            if (vicino == null) {
                Riquadri.togli(p, Riquadri.Posto.SINISTRA);
                continue;
            }
            Riquadri.mostra(p, Riquadri.Posto.SINISTRA, 1500,
                    Riquadri.riga(Riquadri.Icona.FUOCO, "INCENDIO " + Esposti.verso(p.getLocation(), vicino.l), Riquadri.Tinta.ARANCIO),
                    Riquadri.riga(Riquadri.Icona.FUOCO, "FIAMME " + (int) Math.ceil(vicino.forza) + "%",
                            vicino.forza > 50 ? Riquadri.Tinta.ROSSO : Riquadri.Tinta.GIALLO));
        }
    }

    private void disegna(Fuoco f) {
        var mondo = f.l.getWorld();
        if (!mondo.isChunkLoaded(f.l.getBlockX() >> 4, f.l.getBlockZ() >> 4)) return;
        f.forza = Math.min(100, f.forza + 0.4);
        float scala = (float) (0.7 + f.forza / 100.0 * 1.1);
        if (f.disegno == null || !f.disegno.isValid()) f.disegno = Esposti.modello(f.l, "fiamma_0", scala);
        f.disegno.setItemStack(Esposti.pezzo("fiamma_" + giri % 3));
        f.disegno.setTransformation(Esposti.posa(0, scala));
        mondo.spawnParticle(Particle.LARGE_SMOKE, f.l.clone().add(0, scala + 0.4, 0), 4, 0.3, 0.3, 0.3, 0.02);
        mondo.spawnParticle(Particle.FLAME, f.l.clone().add(0, 0.5, 0), 6, 0.5, 0.4, 0.5, 0.01);
        if (giri % 3 == 0) mondo.playSound(f.l, Sound.BLOCK_FIRE_AMBIENT, 1f, 1f);
        for (Player p : mondo.getNearbyPlayers(f.l, 1.3)) p.setFireTicks(30);
    }

    /** Estintore o lancia tenuti premuti sul fuoco. true se in mano c'era uno dei due. */
    boolean getto(Player p) {
        String cosa = Oggetti.tipo(p.getInventory().getItemInMainHand());
        boolean lancia = "lancia".equals(cosa);
        if (!lancia && !"estintore".equals(cosa)) return false;
        if (Stati.legato(p)) return true;
        long ora = System.currentTimeMillis();
        if (ora - ultimoGetto.getOrDefault(p.getUniqueId(), 0L) < 180) return true;
        ultimoGetto.put(p.getUniqueId(), ora);
        if (lancia && plugin.punti.vicino(p.getLocation(), 24, "idrante"::equals) == null) {
            p.sendActionBar(Testo.t("la lancia funziona vicino a un idrante", Testo.ROSSO));
            return true;
        }
        double portata = lancia ? 12 : 5;
        Location occhi = p.getEyeLocation();
        Vector verso = occhi.getDirection();
        for (double d = 1; d <= portata; d += 0.6) {
            Location punto = occhi.clone().add(verso.clone().multiply(d)).add(0, lancia ? -0.012 * d * d : 0, 0);
            if (!punto.getBlock().isPassable()) break;
            p.getWorld().spawnParticle(lancia ? Particle.FALLING_WATER : Particle.CLOUD, punto, lancia ? 5 : 2, 0.08, 0.08, 0.08, 0.01);
        }
        p.getWorld().playSound(occhi, lancia ? Sound.ENTITY_GENERIC_SPLASH : Sound.BLOCK_FIRE_EXTINGUISH, 0.35f, 1.5f);
        for (Fuoco f : List.copyOf(fuochi)) {
            if (!f.l.getWorld().equals(p.getWorld())) continue;
            Vector a = f.l.clone().add(0, 0.6, 0).toVector().subtract(occhi.toVector());
            if (a.length() > portata || a.normalize().dot(verso) < 0.86) continue;
            f.forza -= lancia ? 6 : 4;
            f.hanno.add(p.getUniqueId());
            if (f.forza <= 0) spento(f);
        }
        return true;
    }

    private void spento(Fuoco f) {
        fuochi.remove(f);
        if (f.disegno != null) f.disegno.remove();
        f.l.getWorld().playSound(f.l, Sound.BLOCK_FIRE_EXTINGUISH, 1.5f, 0.8f);
        f.l.getWorld().spawnParticle(Particle.CAMPFIRE_COSY_SMOKE, f.l.clone().add(0, 0.5, 0), 20, 0.4, 0.2, 0.4, 0.02);
        double premio = plugin.getConfig().getDouble("pompieri.premio", 150) / Math.max(1, f.hanno.size());
        for (UUID id : f.hanno) {
            Player p = plugin.getServer().getPlayer(id);
            if (p == null || !plugin.base.fa(p, "pompiere")) continue;
            plugin.base.banca().versa(id, premio);
            p.sendMessage(Testo.msg("incendio spento: +" + Testo.euro(premio), Testo.VERDE));
        }
    }

    void capitano(Player p) {
        if (!plugin.base.fa(p, "pompiere")) {
            plugin.tutorial.dialogo(p, "capitano", List.of("Servono braccia coraggiose!", "Scegli il lavoro con /lavoro", "e poi vai in /servizio."), false, si -> {});
            return;
        }
        plugin.tutorial.dialogo(p, "capitano", List.of("Ecco l'attrezzatura.", "La lancia va vicino a un idrante."), false, si -> {
            for (String id : new String[]{"estintore", "lancia"}) {
                boolean ha = false;
                for (ItemStack i : p.getInventory().getContents()) ha |= id.equals(Oggetti.tipo(i));
                if (!ha) p.getInventory().addItem(Utensili.di(id, 1));
            }
        });
    }

    void spegni() {
        for (Fuoco f : fuochi) if (f.disegno != null) f.disegno.remove();
        fuochi.clear();
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        ultimoGetto.remove(e.getPlayer().getUniqueId());
    }
}
