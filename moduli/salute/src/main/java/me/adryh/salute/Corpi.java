package me.adryh.salute;

import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Percorso;
import me.adryh.base.Prigioni;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import org.bukkit.Bukkit;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Interaction;
import org.bukkit.entity.Mannequin;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Il corpo resta a terra con le sue cose. Chi le prende le chiude in una cassa che si apre dopo 2 giorni:
 * nel frattempo il derubato puo' andare in /assistenza, e lo staff annulla (tutto torna indietro) o approva.
 * La cartina e i documenti restano sempre al proprietario - @Adryh01
 */
final class Corpi implements Listener, CommandExecutor {
    private static final Set<String> RESTANO = Set.of("carta_identita", "passaporto", "visto", "pistola");

    private static final class Corpo {
        UUID vittima;
        String nome;
        List<ItemStack> cose;
        long scade;
        Mannequin disteso;
        Interaction tocco;
        UUID aperto;
    }

    private final SalutePlugin plugin;
    private final NamespacedKey chiaveCorpo, chiaveCassa;
    private final File file;
    private final YamlConfiguration dati;
    private final Map<String, Corpo> corpi = new HashMap<>();

    Corpi(SalutePlugin plugin) {
        this.plugin = plugin;
        chiaveCorpo = new NamespacedKey(plugin, "corpo");
        chiaveCassa = new NamespacedKey(plugin, "cassa");
        file = new File(plugin.getDataFolder(), "casse.yml");
        dati = YamlConfiguration.loadConfiguration(file);
        // corpi rimasti da un riavvio: le cose tornano al proprietario
        ConfigurationSection vecchi = dati.getConfigurationSection("corpi");
        if (vecchi != null) {
            for (String k : vecchi.getKeys(false)) {
                rendi(UUID.fromString(vecchi.getString(k + ".vittima")), oggetti("corpi." + k + ".cose"));
            }
            dati.set("corpi", null);
            salva();
        }
        plugin.getServer().getPluginManager().registerEvents(this, plugin);
        plugin.getServer().getScheduler().runTaskTimer(plugin, this::tick, 40L, 40L);
    }

    private void salva() {
        try {
            dati.save(file);
        } catch (IOException e) {
            plugin.getLogger().warning("casse.yml: " + e.getMessage());
        }
    }

    private List<ItemStack> oggetti(String percorso) {
        List<ItemStack> out = new ArrayList<>();
        for (Object o : dati.getList(percorso, List.of())) if (o instanceof ItemStack i) out.add(i);
        return out;
    }

    // ------------------------------------------------------------------ la morte

    private static boolean resta(ItemStack i) {
        String tipo = Oggetti.tipo(i);
        return Oggetti.intoccabile(i) || tipo != null && RESTANO.contains(tipo);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onMorte(PlayerDeathEvent e) {
        Player p = e.getPlayer();
        Prigioni prigioni = plugin.getServer().getServicesManager().load(Prigioni.class);
        if (p.getGameMode() == GameMode.CREATIVE || Percorso.in(p.getUniqueId())
                || prigioni != null && prigioni.detenuto(p.getUniqueId())) return;
        List<ItemStack> cose = new ArrayList<>();
        ItemStack[] tutto = p.getInventory().getContents();
        for (int s = 0; s < tutto.length; s++) {
            ItemStack i = tutto[s];
            if (i == null || i.getType().isAir() || resta(i)) continue;
            cose.add(i.clone());
            p.getInventory().setItem(s, null);
        }
        e.setKeepInventory(true);
        e.getDrops().clear();
        e.setKeepLevel(true);
        e.setDroppedExp(0);
        stendi(p, cose);
    }

    private void stendi(Player p, List<ItemStack> cose) {
        String id = Long.toString(System.currentTimeMillis(), 36) + p.getName();
        Corpo c = new Corpo();
        c.vittima = p.getUniqueId();
        c.nome = p.getName();
        c.cose = cose;
        c.scade = System.currentTimeMillis() + Math.max(1, plugin.getConfig().getLong("bottino.corpo-minuti", 10)) * 60_000L;
        Location centro = p.getLocation().clone();
        // appoggiato al primo blocco solido sotto
        for (int giu = 0; giu < 20 && centro.getBlock().getRelative(0, -1, 0).isPassable(); giu++) centro.subtract(0, 1, 0);
        centro.setY(Math.floor(centro.getY() + 0.01));
        c.disteso = Ospedale.disteso(p, centro, p.getLocation().getYaw() + 180);
        c.disteso.customName(Testo.t("corpo di " + p.getName(), Testo.ROSSO));
        c.disteso.setCustomNameVisible(true);
        c.tocco = centro.getWorld().spawn(centro, Interaction.class, x -> {
            x.setInteractionWidth(1.5f);
            x.setInteractionHeight(0.7f);
            x.setPersistent(false);
            x.getPersistentDataContainer().set(chiaveCorpo, PersistentDataType.STRING, id);
        });
        corpi.put(id, c);
        scrivi(id, c);
    }

    private void scrivi(String id, Corpo c) {
        dati.set("corpi." + id + ".vittima", c.vittima.toString());
        dati.set("corpi." + id + ".cose", c.cose);
        salva();
    }

    private void togli(String id) {
        Corpo c = corpi.remove(id);
        if (c == null) return;
        if (c.disteso != null) c.disteso.remove();
        if (c.tocco != null) c.tocco.remove();
        dati.set("corpi." + id, null);
        salva();
    }

    @EventHandler
    public void onCorpo(PlayerInteractEntityEvent e) {
        if (!(e.getRightClicked() instanceof Interaction t)) return;
        String id = t.getPersistentDataContainer().get(chiaveCorpo, PersistentDataType.STRING);
        if (id == null) return;
        e.setCancelled(true);
        Player p = e.getPlayer();
        Corpo c = corpi.get(id);
        if (c == null || e.getHand() != EquipmentSlot.HAND || Stati.legato(p) || plugin.ospedale().ricoverato(p)) return;
        if (c.vittima.equals(p.getUniqueId())) {
            rendi(c.vittima, c.cose);
            togli(id);
            p.sendMessage(Testo.msg("hai ripreso le tue cose", Testo.VERDE));
            return;
        }
        if (c.cose.isEmpty()) {
            p.sendActionBar(Testo.t("non ha niente addosso", Testo.GRIGIO));
            return;
        }
        Player altro = c.aperto == null ? null : Bukkit.getPlayer(c.aperto);
        if (altro != null && !altro.equals(p) && altro.getOpenInventory().getTopInventory().getHolder() instanceof Menu) {
            p.sendActionBar(Testo.t("qualcuno sta gia' frugando", Testo.ROSSO));
            return;
        }
        c.aperto = p.getUniqueId();
        fruga(p, id, new LinkedHashSet<>());
    }

    private void fruga(Player p, String id, Set<Integer> scelte) {
        Corpo c = corpi.get(id);
        if (c == null) return;
        Menu m = new Menu("elenco28", "corpo di " + c.nome);
        List<Integer> posti = m.zona("elenco");
        for (int i = 0; i < Math.min(27, c.cose.size()); i++) {
            int n = i;
            ItemStack mostra = c.cose.get(i).clone();
            if (scelte.contains(i)) {
                ItemMeta meta = mostra.getItemMeta();
                meta.setEnchantmentGlintOverride(true);
                meta.lore(List.of(Testo.t("scelto! clicca per lasciarlo", Testo.ORO)));
                mostra.setItemMeta(meta);
            }
            m.metti(posti.get(i), mostra, k -> {
                if (!scelte.remove(n)) scelte.add(n);
                fruga(p, id, scelte);
            });
        }
        m.metti(posti.get(27), Oggetti.icona("cassa_loot", Testo.t(scelte.isEmpty() ? "prendi tutto" : "prendi " + scelte.size() + " cose",
                Testo.ORO), Testo.t("finisce in una cassa sigillata", Testo.GRIGIO),
                Testo.t("si apre tra 2 giorni, se nessuno reclama", Testo.GRIGIO)), k -> sigilla(p, id, scelte));
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), k -> p.closeInventory());
        m.apri(p);
    }

    private void sigilla(Player p, String id, Set<Integer> scelte) {
        Corpo c = corpi.get(id);
        if (c == null || c.cose.isEmpty() || !p.getWorld().equals(c.tocco.getWorld())
                || p.getLocation().distanceSquared(c.tocco.getLocation()) > 25) {
            p.closeInventory();
            return;
        }
        if (p.getInventory().firstEmpty() < 0) {
            p.sendMessage(Testo.msg("libera un posto nello zaino per la cassa", Testo.ROSSO));
            return;
        }
        List<ItemStack> prese = new ArrayList<>(), lasciate = new ArrayList<>();
        for (int i = 0; i < c.cose.size(); i++) (scelte.isEmpty() || scelte.contains(i) ? prese : lasciate).add(c.cose.get(i));
        c.cose = lasciate;
        scrivi(id, c);
        int numero = dati.getInt("prossimo", 1);
        dati.set("prossimo", numero + 1);
        String k = "casse." + numero + ".";
        long ore = Math.max(1, plugin.getConfig().getLong("bottino.ore-attesa", 48));
        dati.set(k + "ladro", p.getUniqueId().toString());
        dati.set(k + "ladro-nome", p.getName());
        dati.set(k + "vittima", c.vittima.toString());
        dati.set(k + "vittima-nome", c.nome);
        dati.set(k + "sblocco", System.currentTimeMillis() + ore * 3_600_000L);
        dati.set(k + "stato", "chiusa");
        dati.set(k + "cose", prese);
        salva();
        p.closeInventory();
        p.getInventory().addItem(cassa(numero, c.nome));
        p.playSound(p.getLocation(), Sound.BLOCK_CHEST_LOCKED, 1f, 0.8f);
        p.sendMessage(Testo.msg("hai chiuso " + prese.size() + " cose nella cassa n." + numero + ": si apre tra " + ore + " ore", Testo.ORO));
        Player v = Bukkit.getPlayer(c.vittima);
        if (v != null) {
            v.sendMessage(Testo.msg("qualcuno ha preso le cose dal tuo corpo: hai " + ore + " ore per scrivere /assistenza", Testo.ROSSO));
        }
        plugin.getLogger().info(p.getName() + " ha preso " + prese.size() + " cose da " + c.nome + " (cassa " + numero + ")");
    }

    private ItemStack cassa(int numero, String di) {
        ItemStack i = Oggetti.icona("cassa_loot", Testo.t("cassa di " + di, Testo.ORO),
                Testo.t("sigillata, n." + numero, Testo.GRIGIO), Testo.t("click destro per provare ad aprirla", Testo.GRIGIO));
        ItemMeta m = i.getItemMeta();
        m.getPersistentDataContainer().set(chiaveCassa, PersistentDataType.INTEGER, numero);
        i.setItemMeta(m);
        return i;
    }

    @EventHandler
    public void onApri(PlayerInteractEvent e) {
        if (e.getAction() != Action.RIGHT_CLICK_AIR && e.getAction() != Action.RIGHT_CLICK_BLOCK) return;
        ItemStack i = e.getItem();
        Integer numero = i == null || !i.hasItemMeta() ? null
                : i.getItemMeta().getPersistentDataContainer().get(chiaveCassa, PersistentDataType.INTEGER);
        if (numero == null) return;
        e.setCancelled(true);
        Player p = e.getPlayer();
        if (e.getHand() != EquipmentSlot.HAND || Stati.legato(p)) return;
        String k = "casse." + numero;
        if (!dati.contains(k)) {
            i.setAmount(0);
            p.sendMessage(Testo.msg("questa cassa e' stata annullata dallo staff", Testo.ROSSO));
            return;
        }
        String stato = dati.getString(k + ".stato", "chiusa");
        long manca = dati.getLong(k + ".sblocco") - System.currentTimeMillis();
        if (stato.equals("assistenza")) {
            p.sendMessage(Testo.msg("cassa bloccata: il proprietario ha chiesto assistenza, decide lo staff", Testo.ROSSO));
        } else if (!stato.equals("approvata") && manca > 0) {
            p.sendActionBar(Testo.t("si apre tra " + manca / 3_600_000 + "h " + manca / 60_000 % 60 + "m", Testo.ORO));
            p.playSound(p.getLocation(), Sound.BLOCK_CHEST_LOCKED, 1f, 1f);
        } else {
            List<ItemStack> cose = oggetti(k + ".cose");
            i.setAmount(0);
            dati.set(k, null);
            salva();
            for (ItemStack cosa : cose) {
                p.getInventory().addItem(cosa).values().forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
            }
            p.playSound(p.getLocation(), Sound.BLOCK_CHEST_OPEN, 1f, 1f);
            p.sendMessage(Testo.msg("hai aperto la cassa: " + cose.size() + " cose", Testo.VERDE));
        }
    }

    // ------------------------------------------------------------------ restituzione

    private void rendi(UUID chi, List<ItemStack> cose) {
        if (cose.isEmpty()) return;
        List<ItemStack> tutte = oggetti("rendi." + chi);
        tutte.addAll(cose);
        dati.set("rendi." + chi, tutte);
        salva();
        consegna(Bukkit.getPlayer(chi));
    }

    /** Ridà le cose appena il proprietario è in piedi e ha posto. */
    private void consegna(Player p) {
        if (p == null || p.isDead() || plugin.ospedale() == null || plugin.ospedale().ricoverato(p)) return;
        List<ItemStack> cose = oggetti("rendi." + p.getUniqueId());
        if (cose.isEmpty()) return;
        List<ItemStack> avanzo = new ArrayList<>();
        for (ItemStack i : cose) avanzo.addAll(p.getInventory().addItem(i.clone()).values());
        if (avanzo.size() == cose.size() && avanzo.equals(cose)) return;
        dati.set("rendi." + p.getUniqueId(), avanzo.isEmpty() ? null : avanzo);
        salva();
        p.sendMessage(Testo.msg(avanzo.isEmpty() ? "ti sono state restituite le tue cose"
                : "restituita una parte delle tue cose: libera spazio per il resto", Testo.VERDE));
    }

    private void tick() {
        long ora = System.currentTimeMillis();
        for (String id : new ArrayList<>(corpi.keySet())) {
            Corpo c = corpi.get(id);
            if (ora < c.scade) continue;
            List<ItemStack> cose = c.cose;
            togli(id);
            rendi(c.vittima, cose);
        }
        Bukkit.getOnlinePlayers().forEach(this::consegna);
    }

    void spegni() {
        for (String id : new ArrayList<>(corpi.keySet())) {
            Corpo c = corpi.get(id);
            List<ItemStack> cose = c.cose;
            UUID v = c.vittima;
            togli(id);
            List<ItemStack> tutte = oggetti("rendi." + v);
            tutte.addAll(cose);
            dati.set("rendi." + v, tutte.isEmpty() ? null : tutte);
        }
        salva();
    }

    // ------------------------------------------------------------------ /assistenza e /lootbox

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (cmd.getName().equals("assistenza")) {
            if (s instanceof Player p) assistenza(p);
            return true;
        }
        String sub = a.length > 0 ? a[0].toLowerCase() : "";
        ConfigurationSection casse = dati.getConfigurationSection("casse");
        if (sub.equals("lista")) {
            if (casse == null || casse.getKeys(false).isEmpty()) {
                s.sendMessage(Testo.msg("nessuna cassa", Testo.GRIGIO));
                return true;
            }
            for (String n : casse.getKeys(false)) {
                s.sendMessage(Testo.msg("n." + n + " " + casse.getString(n + ".ladro-nome") + " da "
                        + casse.getString(n + ".vittima-nome") + " - " + oggetti("casse." + n + ".cose").size() + " cose - "
                        + casse.getString(n + ".stato"), "assistenza".equals(casse.getString(n + ".stato")) ? Testo.ORO : Testo.GRIGIO));
            }
        } else if ((sub.equals("annulla") || sub.equals("approva")) && a.length == 2 && casse != null && casse.contains(a[1])) {
            String k = "casse." + a[1];
            UUID vittima = UUID.fromString(dati.getString(k + ".vittima"));
            Player ladro = Bukkit.getPlayer(UUID.fromString(dati.getString(k + ".ladro")));
            if (sub.equals("annulla")) {
                List<ItemStack> cose = oggetti(k + ".cose");
                dati.set(k, null);
                salva();
                rendi(vittima, cose);
                if (ladro != null) ladro.sendMessage(Testo.msg("la cassa n." + a[1] + " e' stata annullata dallo staff", Testo.ROSSO));
                s.sendMessage(Testo.msg("cassa annullata: le cose tornano al proprietario", Testo.VERDE));
            } else {
                dati.set(k + ".stato", "approvata");
                salva();
                if (ladro != null) ladro.sendMessage(Testo.msg("la cassa n." + a[1] + " e' stata approvata: aprila", Testo.VERDE));
                s.sendMessage(Testo.msg("cassa approvata: chi l'ha presa puo' aprirla", Testo.VERDE));
            }
        } else {
            s.sendMessage(Testo.msg("/lootbox lista | annulla <n> | approva <n>", Testo.GRIGIO));
        }
        return true;
    }

    private void assistenza(Player p) {
        ConfigurationSection casse = dati.getConfigurationSection("casse");
        int n = 0;
        if (casse != null) {
            for (String k : casse.getKeys(false)) {
                if (!p.getUniqueId().toString().equals(casse.getString(k + ".vittima")) || !"chiusa".equals(casse.getString(k + ".stato"))
                        || casse.getLong(k + ".sblocco") < System.currentTimeMillis()) continue;
                casse.set(k + ".stato", "assistenza");
                n++;
                for (Player staff : Bukkit.getOnlinePlayers()) {
                    if (staff.hasPermission("scirocca.admin")) {
                        staff.sendMessage(Testo.msg(p.getName() + " chiede assistenza per la cassa n." + k + " (presa da "
                                + casse.getString(k + ".ladro-nome") + "): /lootbox annulla|approva " + k, Testo.ORO));
                    }
                }
            }
        }
        salva();
        p.sendMessage(n > 0 ? Testo.msg("richiesta mandata: la cassa resta bloccata finche' lo staff non decide", Testo.VERDE)
                : Testo.msg("non ci sono casse con le tue cose da reclamare", Testo.GRIGIO));
    }
}
