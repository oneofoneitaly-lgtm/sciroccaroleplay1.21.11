package me.adryh.citta;

import java.time.Duration;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.EntityEffect;
import net.kyori.adventure.title.Title;
import net.kyori.adventure.key.Key;
import io.papermc.paper.datacomponent.item.DeathProtection;
import io.papermc.paper.datacomponent.DataComponentTypes;
import me.adryh.base.Menu;
import me.adryh.base.Occupazioni;
import me.adryh.base.Oggetti;
import me.adryh.base.Pannello;
import me.adryh.base.Percorso;
import me.adryh.base.Prigioni;
import me.adryh.base.Testo;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.player.PlayerItemConsumeEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataContainer;
import org.bukkit.persistence.PersistentDataType;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Le missioni di chi arriva in citta': partono da sole, una dopo l'altra, e pagano in banca - @Adryh01 */
final class Quest implements Listener, CommandExecutor {
    /** id, titolo nel riquadro, come si fa, dove (destinazione del gps o ""), quanto serve, premio. */
    private record Missione(String id, String titolo, String come, String dove, int quanti, int premio) {}

    private static final List<Missione> MISSIONI = List.of(
            new Missione("tutorial", "FAI IL TUTORIAL", "PARLA CON LE PERSONE", "", 1, 250),
            new Missione("miniera", "SCAVA IN MINIERA", "ROMPI I MINERALI", "miniera", 64, 500),
            new Missione("legna", "TAGLIA LA LEGNA", "DAL BOSCAIOLO", "boscaiolo", 64, 500),
            new Missione("vendi", "VENDI IL RACCOLTO", "PARLA COL BOSCAIOLO", "boscaiolo", 1, 250),
            new Missione("telefono", "COMPRA UN TELEFONO", "AL NEGOZIO", "telefoni", 1, 500),
            new Missione("sim", "METTI LA SIM", "SIM IN MANO, CLICK", "", 1, 250),
            new Missione("lavoro", "TROVA UN LAVORO", "CHIEDI UN POSTO", "lavoro", 1, 350),
            new Missione("noleggio", "NOLEGGIA UN VEICOLO", "AL NOLEGGIO", "noleggio", 1, 250),
            new Missione("banca", "VISITA LA BANCA", "SEGUI LA FRECCIA", "banca", 1, 250),
            new Missione("mangia", "MANGIA QUALCOSA", "COMPRA DEL CIBO", "ristorante", 1, 300));

    private final CittaPlugin plugin;
    private final Noleggio noleggio;
    private final NamespacedKey chiaveNumero, chiaveFatte, chiavePasso, chiaveSenzaGps;
    private final Pannello pannello = new Pannello();
    private final Map<UUID, Long> pronti = new HashMap<>();

    Quest(CittaPlugin plugin, Noleggio noleggio) {
        this.plugin = plugin;
        this.noleggio = noleggio;
        chiaveNumero = new NamespacedKey(plugin, "quest");
        chiaveFatte = new NamespacedKey(plugin, "quest_conto");
        chiavePasso = new NamespacedKey("sciroccatutorial", "tappa");
        chiaveSenzaGps = new NamespacedKey(plugin, "quest_senza_gps");
        plugin.getServer().getScheduler().runTaskTimer(plugin, this::tick, 20L, 20L);
    }

    private static int numero(Player p, NamespacedKey k) {
        return p.getPersistentDataContainer().getOrDefault(k, PersistentDataType.INTEGER, 0);
    }

    private static void scrivi(Player p, NamespacedKey k, int v) {
        p.getPersistentDataContainer().set(k, PersistentDataType.INTEGER, v);
    }

    private Missione corrente(Player p) {
        int n = numero(p, chiaveNumero);
        return n < MISSIONI.size() ? MISSIONI.get(n) : null;
    }

    /** Il simbolo "completata" con l'animazione del totem, poi la scritta con il numero della quest. */
    @SuppressWarnings("UnstableApiUsage")
    private void festeggia(Player p, int quale, int premio) {
        ItemStack simbolo = new ItemStack(Material.PAPER);
        simbolo.setData(DataComponentTypes.ITEM_MODEL, Key.key("rp", "quest_completata"));
        simbolo.setData(DataComponentTypes.DEATH_PROTECTION, DeathProtection.deathProtection().build());
        // l'animazione mostra il "totem" in mano: lo si fa vedere solo al client, l'inventario non cambia
        p.sendEquipmentChange(p, EquipmentSlot.OFF_HAND, simbolo);
        p.playEffect(EntityEffect.PROTECTED_FROM_DEATH);
        plugin.getServer().getScheduler().runTaskLater(plugin, () -> {
            if (p.isOnline()) p.sendEquipmentChange(p, EquipmentSlot.OFF_HAND, p.getInventory().getItemInOffHand());
        }, 5L);
        plugin.getServer().getScheduler().runTaskLater(plugin, () -> {
            if (!p.isOnline()) return;
            p.showTitle(Title.title(Testo.t("quest completata", Testo.VERDE),
                    Testo.t("hai completato la quest " + quale + " di " + MISSIONI.size() + "  +" + Testo.euro(premio), Testo.ORO),
                    Title.Times.times(Duration.ofMillis(300), Duration.ofSeconds(4), Duration.ofMillis(600))));
            p.playSound(p.getLocation(), Sound.UI_TOAST_CHALLENGE_COMPLETE, 0.7f, 1.3f);
        }, 45L);
    }

    private void avanza(Player p, String id, int quanto) {
        Missione m = corrente(p);
        if (m == null || !m.id().equals(id)) return;
        int fatte = numero(p, chiaveFatte) + quanto;
        if (fatte < m.quanti()) {
            scrivi(p, chiaveFatte, fatte);
            return;
        }
        plugin.base.banca().versa(p.getUniqueId(), m.premio());
        scrivi(p, chiaveNumero, numero(p, chiaveNumero) + 1);
        scrivi(p, chiaveFatte, 0);
        plugin.gps.ferma(p);
        p.sendMessage(Testo.msg("quest completata: " + m.titolo().toLowerCase() + "! ", Testo.VERDE)
                .append(Testo.n("+" + Testo.euro(m.premio()) + " in banca", Testo.ORO)));
        festeggia(p, numero(p, chiaveNumero), m.premio());
        Missione prossima = corrente(p);
        p.sendMessage(prossima == null ? Testo.msg("hai finito tutte le quest, complimenti!", Testo.ORO)
                : Testo.msg("nuova quest: " + prossima.titolo().toLowerCase() + " (/quest)", Testo.AZZURRO));
    }

    private void tick() {
        long ora = System.currentTimeMillis();
        for (Player p : plugin.getServer().getOnlinePlayers()) {
            Missione m = corrente(p);
            Prigioni prigioni = plugin.getServer().getServicesManager().load(Prigioni.class);
            // durante tutorial, carcere o ospedale non c'e' il riquadro; e va sempre messo dopo la HUD
            boolean fermo = Percorso.in(p.getUniqueId()) || me.adryh.base.Stati.legato(p)
                    || prigioni != null && prigioni.detenuto(p.getUniqueId());
            if (fermo) pronti.put(p.getUniqueId(), ora + 4000);
            if (m == null || fermo) {
                pannello.togli(p);
                continue;
            }
            controlla(p, m);
            m = corrente(p);
            if (m == null || ora < pronti.getOrDefault(p.getUniqueId(), 0L)) continue;
            punta(p, m);
            mostra(p, m);
        }
    }

    /** Le missioni che si capiscono guardando il giocatore. */
    private void controlla(Player p, Missione m) {
        switch (m.id()) {
            case "tutorial" -> {
                if ("fine".equals(p.getPersistentDataContainer().get(chiavePasso, PersistentDataType.STRING))) avanza(p, m.id(), 1);
            }
            case "telefono" -> {
                for (ItemStack i : p.getInventory().getContents()) {
                    String t = Oggetti.tipo(i);
                    if (t != null && t.startsWith("telefono_")) {
                        avanza(p, m.id(), 1);
                        return;
                    }
                }
            }
            case "sim" -> {
                for (ItemStack i : p.getInventory().getContents()) {
                    String t = Oggetti.tipo(i);
                    if (t != null && t.startsWith("telefono_") && i.getItemMeta().getPersistentDataContainer().getKeys()
                            .stream().anyMatch(k -> k.getKey().equals("numero"))) {
                        avanza(p, m.id(), 1);
                        return;
                    }
                }
            }
            case "lavoro" -> {
                Occupazioni o = plugin.getServer().getServicesManager().load(Occupazioni.class);
                if (o != null && !"cittadino".equals(o.lavoro(p.getUniqueId()))) avanza(p, m.id(), 1);
            }
            case "noleggio" -> {
                if (noleggio.resta(p.getUniqueId()) > 0) avanza(p, m.id(), 1);
            }
            case "banca" -> {
                Location l = plugin.destinazione("banca");
                if (l != null && l.getWorld().equals(p.getWorld()) && l.distanceSquared(p.getLocation()) <= 36) avanza(p, m.id(), 1);
            }
            default -> {
            }
        }
    }

    private void punta(Player p, Missione m) {
        boolean spento = p.getPersistentDataContainer().has(chiaveSenzaGps, PersistentDataType.BYTE);
        Location meta = m.dove().isEmpty() || spento ? null : plugin.destinazione(m.dove());
        plugin.gps.quest(p, meta != null && meta.getWorld().equals(p.getWorld())
                && meta.distanceSquared(p.getLocation()) > 36 ? meta : null, m.dove());
    }

    private void mostra(Player p, Missione m) {
        int n = numero(p, chiaveNumero), fatte = numero(p, chiaveFatte);
        int metri = plugin.gps.metri(p);
        String dove = m.dove().isEmpty() ? m.come() : m.dove().toUpperCase() + (metri >= 0 ? " " + metri + "M" : "");
        Pannello.Riga terza;
        if (m.quanti() > 1) {
            int tacche = fatte * 10 / m.quanti();
            terza = new Pannello.Riga(Pannello.PUNTO, new Pannello.Scritta("=".repeat(tacche), Pannello.VERDE),
                    new Pannello.Scritta("=".repeat(10 - tacche), Pannello.SPENTO),
                    new Pannello.Scritta(" " + fatte + "/" + m.quanti(), Pannello.BIANCO));
        } else {
            terza = new Pannello.Riga(Pannello.PUNTO, new Pannello.Scritta(dove, Pannello.AZZURRO));
        }
        pannello.mostra(p,
                new Pannello.Riga(Pannello.STELLA, new Pannello.Scritta("QUEST " + (n + 1) + "/" + MISSIONI.size(), Pannello.GIALLO)),
                new Pannello.Riga(Pannello.BANDIERA, new Pannello.Scritta(m.titolo(), Pannello.BIANCO)),
                terza,
                new Pannello.Riga(Pannello.MONETA, new Pannello.Scritta("PREMIO ", Pannello.GRIGIO),
                        new Pannello.Scritta(m.premio() + "€", Pannello.VERDE)));
    }

    @EventHandler(priority = EventPriority.MONITOR)
    public void onRompe(BlockBreakEvent e) {
        Player p = e.getPlayer();
        Missione m = corrente(p);
        if (m == null) return;
        // la miniera annulla l'evento solo se il blocco non si puo' prendere (piccone sbagliato)
        if (e.isCancelled()) return;
        Material b = e.getBlock().getType();
        String mano = p.getInventory().getItemInMainHand().getType().name();
        if (m.id().equals("miniera") && mano.endsWith("_PICKAXE") && (b.name().endsWith("_ORE") || b == Material.STONE
                || b == Material.DEEPSLATE || b == Material.COBBLESTONE || b == Material.ANCIENT_DEBRIS)) {
            avanza(p, "miniera", 1);
        } else if (m.id().equals("legna") && org.bukkit.Tag.LOGS.isTagged(b)) {
            avanza(p, "legna", 1);
        }
    }

    @EventHandler(ignoreCancelled = true)
    public void onMangia(PlayerItemConsumeEvent e) {
        avanza(e.getPlayer(), "mangia", 1);
    }

    /** Chiamato quando si vende qualcosa al minatore o al boscaiolo. */
    void venduto(Player p) {
        avanza(p, "vendi", 1);
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        pronti.put(e.getPlayer().getUniqueId(), System.currentTimeMillis() + 5000);
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        pannello.togli(e.getPlayer());
        pronti.remove(e.getPlayer().getUniqueId());
    }

    void spegni() {
        plugin.getServer().getOnlinePlayers().forEach(pannello::togli);
    }

    // ------------------------------------------------------------------ /quest

    private void apri(Player p) {
        Menu menu = new Menu("elenco28", "le tue quest");
        List<Integer> posti = menu.zona("elenco");
        int n = numero(p, chiaveNumero);
        for (int i = 0; i < MISSIONI.size(); i++) {
            Missione m = MISSIONI.get(i);
            String modello = i < n ? "quest_fatta" : i == n ? "quest_attiva" : "quest_chiusa";
            List<net.kyori.adventure.text.Component> righe = new ArrayList<>();
            righe.add(Testo.t("premio " + Testo.euro(m.premio()) + " in banca", Testo.ORO));
            if (i < n) {
                righe.add(Testo.t("completata", Testo.VERDE));
            } else if (i == n) {
                righe.add(Testo.t(m.come().toLowerCase(), Testo.GRIGIO));
                righe.add(Testo.t(numero(p, chiaveFatte) + " su " + m.quanti(), Testo.AZZURRO));
                if (!m.dove().isEmpty()) righe.add(Testo.t("clicca: freccia accesa o spenta", Testo.VERDE));
            } else {
                righe.add(Testo.t("si sblocca dopo quella prima", Testo.GRIGIO));
            }
            ItemStack icona = Oggetti.icona(modello, Testo.t((i + 1) + ". " + m.titolo().toLowerCase(),
                    i < n ? Testo.VERDE : i == n ? Testo.ORO : Testo.GRIGIO), righe);
            boolean attiva = i == n;
            menu.metti(posti.get(i < 5 ? 8 + i : 15 + i - 5), icona, c -> {
                if (!attiva || m.dove().isEmpty()) return;
                PersistentDataContainer d = p.getPersistentDataContainer();
                if (d.has(chiaveSenzaGps, PersistentDataType.BYTE)) {
                    d.remove(chiaveSenzaGps);
                    if (plugin.destinazione(m.dove()) == null) {
                        p.sendMessage(Testo.msg("questo posto non e' ancora segnato: chiedi allo staff", Testo.ROSSO));
                    }
                } else {
                    d.set(chiaveSenzaGps, PersistentDataType.BYTE, (byte) 1);
                    plugin.gps.ferma(p);
                }
                p.closeInventory();
            });
        }
        menu.apri(p);
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (a.length == 2 && s.hasPermission("scirocca.admin")) {
            Player t = plugin.getServer().getPlayerExact(a[1]);
            if (t == null) {
                s.sendMessage(Testo.msg("giocatore non trovato", Testo.ROSSO));
            } else {
                scrivi(t, chiaveNumero, a[0].equalsIgnoreCase("salta") ? numero(t, chiaveNumero) + 1 : 0);
                scrivi(t, chiaveFatte, 0);
                plugin.gps.ferma(t);
                s.sendMessage(Testo.msg("quest di " + t.getName() + " aggiornata", Testo.VERDE));
            }
        } else if (s instanceof Player p) {
            apri(p);
        }
        return true;
    }
}
