package me.adryh.carceri;

import me.adryh.base.Occupazioni;
import me.adryh.base.Prigioni;
import me.adryh.base.Testo;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.title.Title;
import org.bukkit.Location;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.block.BlockPlaceEvent;
import org.bukkit.event.player.PlayerCommandPreprocessEvent;
import org.bukkit.event.player.PlayerDropItemEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerRespawnEvent;
import org.bukkit.plugin.ServicePriority;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.Set;
import java.util.UUID;

/** Celle numerate, arresti con pena a tempo (si conta solo il tempo online) - @Adryh01 */
public final class CarceriPlugin extends JavaPlugin implements Listener, Prigioni {
    private static final Set<String> PERMESSI = Set.of("urla", "sussurra", "sussura", "msg", "r", "tell", "w", "pena", "salute");
    private static final Set<String> FORZE = Set.of("polizia", "carabinieri", "finanza", "militare", "giudice");

    /** Nessuna pena puo' superare questi minuti, anche sommando le condanne. */
    private static final int MASSIMO = 15;

    private final Random caso = new Random();
    private File archivio;
    private YamlConfiguration dati;
    private me.adryh.base.Pannello riquadro;
    private final java.util.Map<UUID, Long> entrati = new java.util.HashMap<>();
    private int secondi;

    @Override
    public void onEnable() {
        archivio = new File(getDataFolder(), "carceri.yml");
        dati = YamlConfiguration.loadConfiguration(archivio);
        riquadro = new me.adryh.base.Pannello();
        getServer().getServicesManager().register(Prigioni.class, this, this, ServicePriority.Normal);
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getScheduler().runTaskTimer(this, this::tick, 10L, 10L);
    }

    @Override
    public void onDisable() {
        getServer().getOnlinePlayers().forEach(riquadro::togli);
        salva();
    }

    private void salva() {
        try {
            dati.save(archivio);
        } catch (IOException e) {
            getLogger().warning("carceri.yml non salvato: " + e.getMessage());
        }
    }

    // ------------------------------------------------------------------ posizioni

    private void scrivi(String chiave, Location l) {
        dati.set(chiave + ".mondo", l.getWorld().getName());
        dati.set(chiave + ".x", l.getX());
        dati.set(chiave + ".y", l.getY());
        dati.set(chiave + ".z", l.getZ());
        dati.set(chiave + ".yaw", l.getYaw());
    }

    private Location leggi(String chiave) {
        var mondo = getServer().getWorld(dati.getString(chiave + ".mondo", ""));
        return mondo == null ? null : new Location(mondo, dati.getDouble(chiave + ".x"), dati.getDouble(chiave + ".y"),
                dati.getDouble(chiave + ".z"), (float) dati.getDouble(chiave + ".yaw"), 0);
    }

    private List<String> celle() {
        ConfigurationSection c = dati.getConfigurationSection("celle");
        List<String> out = c == null ? new ArrayList<>() : new ArrayList<>(c.getKeys(false));
        out.removeIf(n -> leggi("celle." + n) == null);
        out.sort((a, b) -> Integer.compare(Integer.parseInt(a), Integer.parseInt(b)));
        return out;
    }

    /** Una cella a caso, meglio se vuota. */
    private String sceglie() {
        List<String> tutte = celle();
        if (tutte.isEmpty()) return null;
        List<String> libere = new ArrayList<>(tutte);
        ConfigurationSection d = dati.getConfigurationSection("detenuti");
        if (d != null) d.getKeys(false).forEach(id -> libere.remove(d.getString(id + ".cella")));
        List<String> da = libere.isEmpty() ? tutte : libere;
        return da.get(caso.nextInt(da.size()));
    }

    // ------------------------------------------------------------------ servizio

    @Override
    public boolean detenuto(UUID chi) {
        return dati.isConfigurationSection("detenuti." + chi);
    }

    @Override
    public boolean arresta(String chiArresta, Player preso, int minuti, String motivo) {
        String chiave = "detenuti." + preso.getUniqueId();
        String cella = detenuto(preso.getUniqueId()) ? dati.getString(chiave + ".cella") : null;
        if (cella == null || leggi("celle." + cella) == null) cella = sceglie();
        if (cella == null) return false;
        minuti = Math.max(1, Math.min(MASSIMO, minuti));
        dati.set(chiave + ".nome", preso.getName());
        dati.set(chiave + ".cella", cella);
        dati.set(chiave + ".resta", minuti * 60);
        dati.set(chiave + ".totale", minuti * 60);
        dati.set(chiave + ".motivo", motivo);
        dati.set(chiave + ".agente", chiArresta);
        salva();
        preso.leaveVehicle();
        preso.closeInventory();
        preso.teleport(leggi("celle." + cella));
        preso.playSound(preso.getLocation(), Sound.BLOCK_IRON_DOOR_CLOSE, 1f, 0.8f);
        preso.sendMessage(Testo.msg("sei stato arrestato: " + minuti + " minuti", Testo.ROSSO));
        return true;
    }

    @Override
    public void scarcera(Player p) {
        dati.set("detenuti." + p.getUniqueId(), null);
        salva();
        Location uscita = leggi("uscita");
        p.leaveVehicle();
        p.teleport(uscita != null ? uscita : p.getWorld().getSpawnLocation());
        p.playSound(p.getLocation(), Sound.BLOCK_IRON_DOOR_OPEN, 1f, 1f);
        riquadro.togli(p);
        p.showTitle(Title.title(Testo.t("sei stato scarcerato", Testo.VERDE),
                Testo.t("attento: se sbagli ancora torni in cella", Testo.ORO),
                Title.Times.times(Duration.ofMillis(300), Duration.ofSeconds(5), Duration.ofSeconds(1))));
        p.sendMessage(Testo.msg("sei libero", Testo.VERDE));
    }

    // ------------------------------------------------------------------ chi e' dentro resta dentro

    private void tick() {
        secondi++;
        for (Player p : getServer().getOnlinePlayers()) {
            if (!detenuto(p.getUniqueId()) || p.isDead()) continue;
            String chiave = "detenuti." + p.getUniqueId();
            String cella = dati.getString(chiave + ".cella");
            Location l = leggi("celle." + cella);
            if (l == null) continue;
            if (!p.getWorld().equals(l.getWorld()) || p.getLocation().distance(l) > dati.getDouble("celle." + cella + ".raggio", 3.5)) {
                p.leaveVehicle();
                p.teleport(l);
            }
            int resta = Math.min(MASSIMO * 60, dati.getInt(chiave + ".resta"));
            if (secondi % 2 == 0) dati.set(chiave + ".resta", --resta);
            if (resta <= 0) scarcera(p);
            // appena entrato si aspetta la HUD: il riquadro deve stare nella boss bar dopo la sua
            else if (System.currentTimeMillis() - entrati.getOrDefault(p.getUniqueId(), 0L) > 5000) {
                riquadro(p, resta, resta / (double) Math.max(1, dati.getInt(chiave + ".totale", MASSIMO * 60)),
                        dati.getString(chiave + ".motivo", "reato"), dati.getString(chiave + ".agente", "-"));
            }
        }
        if (secondi % 60 == 0) salva();
    }

    private void riquadro(Player p, int resta, double parte, String motivo, String agente) {
        int tacche = (int) Math.ceil(Math.max(0, Math.min(1, parte)) * 10);
        riquadro.mostra(p,
                new me.adryh.base.Pannello.Riga(0, scritta("IN PRIGIONE", 3)),
                new me.adryh.base.Pannello.Riga(1, scritta("=".repeat(tacche), tacche <= 2 ? 5 : 3),
                        scritta("=".repeat(10 - tacche), 7), scritta(" " + tempo(resta), 0)),
                new me.adryh.base.Pannello.Riga(2, scritta("MOTIVO ", 1), scritta(motivo, 0)),
                new me.adryh.base.Pannello.Riga(3, scritta("AGENTE ", 1), scritta(agente, 6)));
    }

    private static me.adryh.base.Pannello.Scritta scritta(String testo, int tinta) {
        return new me.adryh.base.Pannello.Scritta(testo, tinta);
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        riquadro.togli(e.getPlayer());
        entrati.remove(e.getPlayer().getUniqueId());
    }

    private static String tempo(int s) {
        return s / 60 + ":" + String.format("%02d", s % 60);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onComando(PlayerCommandPreprocessEvent e) {
        Player p = e.getPlayer();
        if (!detenuto(p.getUniqueId()) || p.hasPermission("scirocca.admin")) return;
        String c = e.getMessage().substring(1).split(" ")[0].toLowerCase();
        if (PERMESSI.contains(c)) return;
        e.setCancelled(true);
        p.sendMessage(Testo.msg("sei in carcere: non puoi usare questo comando", Testo.ROSSO));
    }

    private boolean dentro(Player p) {
        return detenuto(p.getUniqueId()) && !p.hasPermission("scirocca.admin");
    }

    @EventHandler public void onRompe(BlockBreakEvent e) { if (dentro(e.getPlayer())) e.setCancelled(true); }
    @EventHandler public void onPiazza(BlockPlaceEvent e) { if (dentro(e.getPlayer())) e.setCancelled(true); }
    @EventHandler public void onButta(PlayerDropItemEvent e) { if (dentro(e.getPlayer())) e.setCancelled(true); }

    @EventHandler
    public void onRinasce(PlayerRespawnEvent e) {
        UUID chi = e.getPlayer().getUniqueId();
        if (!detenuto(chi)) return;
        Location l = leggi("celle." + dati.getString("detenuti." + chi + ".cella"));
        if (l != null) e.setRespawnLocation(l);
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        Player p = e.getPlayer();
        entrati.put(p.getUniqueId(), System.currentTimeMillis());
        if (detenuto(p.getUniqueId())) p.sendMessage(Testo.msg("sei ancora in carcere", Testo.ROSSO));
    }

    // ------------------------------------------------------------------ comandi

    private boolean puoScarcerare(CommandSender s) {
        if (!(s instanceof Player p) || p.hasPermission("scirocca.admin")) return true;
        Occupazioni o = getServer().getServicesManager().load(Occupazioni.class);
        return o != null && FORZE.contains(o.lavoro(p.getUniqueId())) && o.inServizio(p.getUniqueId()) && !detenuto(p.getUniqueId());
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        switch (cmd.getName()) {
            case "pena" -> {
                if (!(s instanceof Player p)) return true;
                String chiave = "detenuti." + p.getUniqueId();
                if (!detenuto(p.getUniqueId())) p.sendMessage(Testo.msg("non hai pene da scontare", Testo.VERDE));
                else p.sendMessage(Testo.msg("cella " + dati.getString(chiave + ".cella") + ", mancano " + tempo(dati.getInt(chiave + ".resta"))
                        + " - " + dati.getString(chiave + ".motivo"), Testo.ORO));
            }
            case "scarcera" -> {
                Player t = a.length == 1 ? getServer().getPlayerExact(a[0]) : null;
                if (!puoScarcerare(s)) s.sendMessage(Testo.msg("solo forze dell'ordine e giudici in servizio", Testo.ROSSO));
                else if (t == null || !detenuto(t.getUniqueId())) s.sendMessage(Testo.msg("/scarcera <detenuto online>", Testo.GRIGIO));
                else {
                    scarcera(t);
                    s.sendMessage(Testo.msg(t.getName() + " e' stato scarcerato", Testo.VERDE));
                }
            }
            default -> cella(s, a);
        }
        return true;
    }

    private static int numero(String s) {
        try {
            return Integer.parseInt(s);
        } catch (NumberFormatException e) {
            return -1;
        }
    }

    private void cella(CommandSender s, String[] a) {
        String cosa = a.length == 0 ? "" : a[0].toLowerCase();
        if (cosa.equals("lista")) {
            List<String> tutte = celle();
            if (tutte.isEmpty()) s.sendMessage(Testo.msg("nessuna cella: mettiti dentro una cella e scrivi /cella crea", Testo.GRIGIO));
            for (String n : tutte) {
                Location l = leggi("celle." + n);
                s.sendMessage(Testo.msg("cella " + n + ": " + l.getBlockX() + " " + l.getBlockY() + " " + l.getBlockZ(), NamedTextColor.WHITE));
            }
            return;
        }
        if (!(s instanceof Player p)) return;
        switch (cosa) {
            case "crea" -> {
                int n = a.length >= 2 ? numero(a[1]) : 1;
                while (a.length < 2 && dati.isConfigurationSection("celle." + n)) n++;
                double raggio = 3.5;
                if (a.length >= 3 && numero(a[2]) >= 1) raggio = numero(a[2]);
                if (n < 1) {
                    p.sendMessage(Testo.msg("il numero della cella deve essere positivo", Testo.ROSSO));
                    return;
                }
                scrivi("celle." + n, p.getLocation());
                dati.set("celle." + n + ".raggio", raggio);
                salva();
                p.sendMessage(Testo.msg("cella " + n + " impostata qui", Testo.VERDE));
            }
            case "rimuovi" -> {
                if (a.length == 2 && dati.isConfigurationSection("celle." + a[1])) {
                    dati.set("celle." + a[1], null);
                    salva();
                    p.sendMessage(Testo.msg("cella " + a[1] + " rimossa", Testo.VERDE));
                } else p.sendMessage(Testo.msg("/cella rimuovi <numero>", Testo.GRIGIO));
            }
            case "vai" -> {
                Location l = a.length == 2 ? leggi("celle." + a[1]) : null;
                if (l != null) p.teleport(l);
                else p.sendMessage(Testo.msg("/cella vai <numero>", Testo.GRIGIO));
            }
            case "uscita" -> {
                scrivi("uscita", p.getLocation());
                salva();
                p.sendMessage(Testo.msg("chi viene scarcerato uscira' qui", Testo.VERDE));
            }
            default -> p.sendMessage(Testo.msg("/cella crea [numero] [raggio] | rimuovi <numero> | lista | vai <numero> | uscita", Testo.GRIGIO));
        }
    }
}
