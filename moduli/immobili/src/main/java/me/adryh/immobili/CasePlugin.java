package me.adryh.immobili;

import me.adryh.base.BasePlugin;
import me.adryh.base.Esposti;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Punti;
import me.adryh.base.Riquadri;
import me.adryh.base.Scelte;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import me.adryh.tutorial.TutorialPlugin;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.Tag;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.data.Bisected;
import org.bukkit.block.data.type.Door;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.event.Event;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.block.BlockRedstoneEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Case in vendita: si comprano dal cartello, la porta si chiude, la chiave apre - @Adryh01 */
public final class CasePlugin extends JavaPlugin implements Listener {
    private BasePlugin base;
    private TutorialPlugin tutorial;
    private Punti punti;
    private File file;
    private YamlConfiguration dati;
    private NamespacedKey chiave;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        base = BasePlugin.get();
        tutorial = JavaPlugin.getPlugin(TutorialPlugin.class);
        chiave = new NamespacedKey(this, "casa");
        file = new File(getDataFolder(), "case.yml");
        dati = YamlConfiguration.loadConfiguration(file);
        punti = new Punti(this, "punti.yml", this::crea);
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getScheduler().runTaskTimer(this, this::giro, 40L, 20L);
    }

    @Override
    public void onDisable() {
        if (punti != null) punti.spegni();
    }

    private void salva() {
        try {
            dati.save(file);
        } catch (IOException e) {
            getLogger().warning("case.yml non salvato: " + e.getMessage());
        }
    }

    private List<Entity> crea(String id, ConfigurationSection s) {
        Location l = punti.dove(id);
        if ("immobiliare".equals(s.getString("tipo"))) {
            return tutorial.banco(l, "immobiliare", "agenzia immobiliare", "case in vendita");
        }
        String casa = s.getString("casa", "");
        ConfigurationSection c = dati.getConfigurationSection(casa);
        List<Entity> out = new ArrayList<>();
        if (c == null) return out;
        boolean venduta = c.getString("padrone") != null;
        out.add(Esposti.modello(l, venduta ? "cartello_venduto" : "cartello_vendesi", 0.8f));
        out.add(Esposti.zona(l, 1.0f, 1.4f));
        out.add(Esposti.scritta(l.clone().add(0, 1.6, 0), Testo.t(casa, Testo.ORO).appendNewline().append(venduta
                ? Testo.t("di " + c.getString("nome", "?"), NamedTextColor.WHITE)
                : Testo.t("in vendita ", NamedTextColor.WHITE).append(Testo.n(Testo.euro(c.getDouble("prezzo")), Testo.VERDE)))));
        return out;
    }

    private void aggiorna(String casa) {
        for (String id : punti.tutti()) {
            if (casa.equals(punti.dati(id).getString("casa"))) punti.rinfresca(id);
        }
    }

    // ------------------------------------------------------------------ porte

    private Block porta(String casa) {
        ConfigurationSection c = dati.getConfigurationSection(casa);
        var mondo = c == null ? null : getServer().getWorld(c.getString("mondo", ""));
        return mondo == null ? null : mondo.getBlockAt(c.getInt("x"), c.getInt("y"), c.getInt("z"));
    }

    /** La casa di quella porta (una delle due meta'), null se e' una porta qualsiasi. */
    private String di(Block b) {
        if (!Tag.DOORS.isTagged(b.getType())) return null;
        if (((Door) b.getBlockData()).getHalf() == Bisected.Half.TOP) b = b.getRelative(BlockFace.DOWN);
        for (String casa : dati.getKeys(false)) {
            if (b.equals(porta(casa))) return casa;
        }
        return null;
    }

    private boolean padrone(Player p, String casa) {
        return p.getUniqueId().toString().equals(dati.getString(casa + ".padrone"));
    }

    private String codice(String casa) {
        return casa + ":" + dati.getString(casa + ".codice", "");
    }

    private String chiaveDi(ItemStack i) {
        return i == null || !i.hasItemMeta() ? null : i.getItemMeta().getPersistentDataContainer().get(chiave, PersistentDataType.STRING);
    }

    private void daiChiave(Player p, String casa) {
        ItemStack i = Oggetti.icona("chiave_casa", Testo.t("chiave di " + casa, Testo.ORO), Testo.t("apre la porta di casa", Testo.GRIGIO));
        ItemMeta m = i.getItemMeta();
        m.getPersistentDataContainer().set(chiave, PersistentDataType.STRING, codice(casa));
        i.setItemMeta(m);
        p.getInventory().addItem(i).values().forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
    }

    private boolean puoAprire(Player p, String casa) {
        return padrone(p, casa) || dati.getStringList(casa + ".coinquilini").contains(p.getUniqueId().toString())
                || dati.getString(casa + ".padrone") != null && codice(casa).equals(chiaveDi(p.getInventory().getItemInMainHand()))
                || base.staff(p) && p.isSneaking();
    }

    @EventHandler
    public void onPorta(PlayerInteractEvent e) {
        if (e.getAction() != Action.RIGHT_CLICK_BLOCK) return;
        Block b = e.getClickedBlock();
        String casa = di(b);
        if (casa == null) return;
        Player p = e.getPlayer();
        Block sotto = porta(casa);
        ConfigurationSection c = dati.getConfigurationSection(casa);
        // da dentro si esce sempre
        double lato = (p.getLocation().getX() - (sotto.getX() + 0.5)) * c.getInt("nx")
                + (p.getLocation().getZ() - (sotto.getZ() + 0.5)) * c.getInt("nz");
        if (Stati.legato(p) || !puoAprire(p, casa) && lato >= 0) {
            e.setUseInteractedBlock(Event.Result.DENY);
            e.setUseItemInHand(Event.Result.DENY);
            if (e.getHand() == EquipmentSlot.HAND) {
                p.sendActionBar(Testo.t(c.getString("padrone") == null ? "casa in vendita: guarda il cartello" : "chiusa a chiave", Testo.ROSSO));
                p.playSound(b.getLocation(), Sound.BLOCK_CHEST_LOCKED, 1f, 1f);
            }
            return;
        }
        if (b.getType() == Material.IRON_DOOR && e.getHand() == EquipmentSlot.HAND) {
            e.setCancelled(true);
            Door d = (Door) sotto.getBlockData();
            d.setOpen(!d.isOpen());
            sotto.setBlockData(d, true);
            p.getWorld().playSound(sotto.getLocation(), d.isOpen() ? Sound.BLOCK_IRON_DOOR_OPEN : Sound.BLOCK_IRON_DOOR_CLOSE, 1f, 1f);
        }
    }

    @EventHandler(ignoreCancelled = true)
    public void onRompe(BlockBreakEvent e) {
        if (di(e.getBlock()) == null && di(e.getBlock().getRelative(BlockFace.UP)) == null) return;
        if (base.staff(e.getPlayer()) && e.getPlayer().getGameMode() == GameMode.CREATIVE) return;
        e.setCancelled(true);
    }

    @EventHandler
    public void onRedstone(BlockRedstoneEvent e) {
        if (di(e.getBlock()) != null) e.setNewCurrent(e.getOldCurrent());
    }

    // ------------------------------------------------------------------ comprare e vendere

    @EventHandler
    public void onEntita(PlayerInteractEntityEvent e) {
        if (e.getHand() != EquipmentSlot.HAND) return;
        Player p = e.getPlayer();
        String id = punti.di(e.getRightClicked());
        if (id == null) return;
        e.setCancelled(true);
        if (Stati.legato(p) || tutorial.parlando(p)) return;
        if ("immobiliare".equals(punti.dati(id).getString("tipo"))) catalogo(p);
        else scheda(p, punti.dati(id).getString("casa", ""));
    }

    private void catalogo(Player p) {
        Menu m = new Menu("negozio", "case in vendita");
        List<Integer> posti = m.zona("elenco");
        int n = 0;
        for (String casa : dati.getKeys(false)) {
            if (n >= posti.size() || dati.getString(casa + ".padrone") != null) continue;
            Block porta = porta(casa);
            String dove = porta == null ? "" : Esposti.verso(p.getLocation(), porta.getLocation());
            m.metti(posti.get(n++), Oggetti.icona("cartello_vendesi", Testo.t(casa, Testo.ORO),
                    Testo.n(Testo.euro(dati.getDouble(casa + ".prezzo")), Testo.VERDE), Testo.t(dove, Testo.GRIGIO),
                    Testo.t("si compra dal cartello", Testo.GRIGIO)));
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private void scheda(Player p, String casa) {
        if (!dati.isConfigurationSection(casa)) return;
        String padrone = dati.getString(casa + ".padrone");
        if (padrone != null) {
            p.sendMessage(Testo.msg(padrone(p, casa) ? casa + " e' tua: /casa chiave | invita | vendi"
                    : casa + " e' di " + dati.getString(casa + ".nome"), Testo.AZZURRO));
            return;
        }
        double prezzo = dati.getDouble(casa + ".prezzo");
        Scelte.conferma(p, "compra casa", "chiave_casa", Testo.t(casa, Testo.ORO),
                List.of(Testo.n(Testo.euro(prezzo), Testo.VERDE), Testo.t("resta tua per sempre", Testo.GRIGIO)), "compra", () -> {
                    if (!dati.isConfigurationSection(casa) || dati.getString(casa + ".padrone") != null) return;
                    long mie = dati.getKeys(false).stream().filter(c -> padrone(p, c)).count();
                    if (mie >= getConfig().getInt("case-a-testa", 2)) {
                        p.sendMessage(Testo.msg("hai gia' troppe case", Testo.ROSSO));
                        return;
                    }
                    if (!base.banca().preleva(p.getUniqueId(), prezzo)) {
                        p.sendMessage(Testo.msg("non hai abbastanza soldi in banca", Testo.ROSSO));
                        return;
                    }
                    dati.set(casa + ".padrone", p.getUniqueId().toString());
                    dati.set(casa + ".nome", p.getName());
                    dati.set(casa + ".codice", UUID.randomUUID().toString().substring(0, 8));
                    dati.set(casa + ".coinquilini", null);
                    salva();
                    aggiorna(casa);
                    daiChiave(p, casa);
                    base.fatture().scontrinoDiretto(p, "Agenzia immobiliare", casa, prezzo, List.of());
                    p.playSound(p.getLocation(), Sound.UI_TOAST_CHALLENGE_COMPLETE, 0.8f, 1.2f);
                });
    }

    /** La casa propria: quella piu' vicina, se se ne ha piu' di una. */
    private String mia(Player p) {
        String meglio = null;
        double d = Double.MAX_VALUE;
        for (String casa : dati.getKeys(false)) {
            Block porta = porta(casa);
            if (!padrone(p, casa) || porta == null) continue;
            double q = porta.getWorld().equals(p.getWorld()) ? porta.getLocation().distanceSquared(p.getLocation()) : Double.MAX_VALUE / 2;
            if (q < d) {
                d = q;
                meglio = casa;
            }
        }
        return meglio;
    }

    private void giro() {
        for (String casa : dati.getKeys(false)) {
            Block porta = porta(casa);
            if (porta == null || !porta.getWorld().isChunkLoaded(porta.getX() >> 4, porta.getZ() >> 4)) continue;
            for (Player p : porta.getWorld().getNearbyPlayers(porta.getLocation().add(0.5, 0, 0.5), 4)) {
                String padrone = dati.getString(casa + ".padrone");
                Riquadri.mostra(p, Riquadri.Posto.CENTRO, 1800,
                        Riquadri.riga(Riquadri.Icona.CASA, casa, Riquadri.Tinta.GIALLO),
                        padrone == null
                                ? Riquadri.riga(Riquadri.Icona.CASA, "IN VENDITA " + Math.round(dati.getDouble(casa + ".prezzo")) + " €", Riquadri.Tinta.VERDE)
                                : Riquadri.riga(Riquadri.Icona.CASA, padrone(p, casa) ? "CASA TUA" : "DI " + dati.getString(casa + ".nome"), Riquadri.Tinta.BIANCO));
            }
        }
    }

    // ------------------------------------------------------------------ comandi

    private void crea(Player p, String[] a) {
        if (a.length < 3 || !a[1].matches("[A-Za-z0-9_]{2,16}") || !a[2].matches("\\d{1,8}")) {
            p.sendMessage(Testo.msg("guarda la porta: /casa crea <nome> <prezzo>", Testo.GRIGIO));
            return;
        }
        Block b = p.getTargetBlockExact(5);
        if (b == null || !Tag.DOORS.isTagged(b.getType())) {
            p.sendMessage(Testo.msg("guarda la porta della casa da fuori", Testo.ROSSO));
            return;
        }
        if (((Door) b.getBlockData()).getHalf() == Bisected.Half.TOP) b = b.getRelative(BlockFace.DOWN);
        if (dati.isConfigurationSection(a[1]) || di(b) != null) {
            p.sendMessage(Testo.msg("nome o porta gia' usati", Testo.ROSSO));
            return;
        }
        // la normale della porta punta verso chi la sta creando (fuori)
        double dx = p.getLocation().getX() - (b.getX() + 0.5), dz = p.getLocation().getZ() - (b.getZ() + 0.5);
        int nx = Math.abs(dx) > Math.abs(dz) ? (int) Math.signum(dx) : 0, nz = nx == 0 ? (int) Math.signum(dz) : 0;
        ConfigurationSection c = dati.createSection(a[1]);
        c.set("mondo", b.getWorld().getName());
        c.set("x", b.getX());
        c.set("y", b.getY());
        c.set("z", b.getZ());
        c.set("nx", nx);
        c.set("nz", nz);
        c.set("prezzo", Double.parseDouble(a[2]));
        salva();
        // il cartello a fianco della porta, voltato verso la strada
        Location l = b.getLocation().add(0.5 + nx - nz * 1.2, 0, 0.5 + nz + nx * 1.2);
        l.setYaw((float) Math.toDegrees(Math.atan2(-nx, nz)));
        punti.nuovo("cartello", l, Map.of("casa", a[1]));
        p.sendMessage(Testo.msg(a[1] + " in vendita", Testo.VERDE));
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        String sub = a.length > 0 ? a[0].toLowerCase() : "";
        boolean admin = p.hasPermission("scirocca.admin");
        if (admin && sub.equals("crea")) {
            crea(p, a);
        } else if (admin && sub.equals("npc")) {
            Location l = p.getLocation();
            l.setYaw(Math.round((l.getYaw() + 180f) / 45f) * 45f);
            punti.nuovo("immobiliare", l, Map.of());
        } else if (admin && sub.equals("togli")) {
            String casa = a.length > 1 ? a[1] : "";
            String npc = punti.vicino(p.getLocation(), 4, "immobiliare"::equals);
            if (dati.isConfigurationSection(casa)) {
                for (String id : punti.tutti()) if (casa.equals(punti.dati(id).getString("casa"))) punti.togli(id);
                dati.set(casa, null);
                salva();
                p.sendMessage(Testo.msg(casa + " tolta", Testo.VERDE));
            } else if (npc != null) {
                punti.togli(npc);
            } else {
                p.sendMessage(Testo.msg("/casa togli <nome>", Testo.GRIGIO));
            }
        } else if (sub.equals("mie")) {
            List<String> mie = dati.getKeys(false).stream().filter(c -> padrone(p, c)).toList();
            p.sendMessage(Testo.msg(mie.isEmpty() ? "non hai case" : "le tue case: " + String.join(", ", mie), Testo.AZZURRO));
        } else if (List.of("chiave", "invita", "caccia", "vendi").contains(sub)) {
            propria(p, sub, a);
        } else {
            p.sendMessage(Testo.msg("/casa mie|chiave|invita <nome>|caccia <nome>|vendi" + (admin ? "|crea|togli|npc" : ""), Testo.GRIGIO));
        }
        return true;
    }

    private void propria(Player p, String sub, String[] a) {
        String casa = mia(p);
        if (casa == null) {
            p.sendMessage(Testo.msg("non hai case", Testo.ROSSO));
            return;
        }
        if (sub.equals("chiave")) {
            double costo = getConfig().getDouble("nuova-chiave", 100);
            if (!base.banca().preleva(p.getUniqueId(), costo)) {
                p.sendMessage(Testo.msg("servono " + Testo.euro(costo), Testo.ROSSO));
                return;
            }
            // serratura nuova: le chiavi vecchie non aprono piu'
            dati.set(casa + ".codice", UUID.randomUUID().toString().substring(0, 8));
            salva();
            daiChiave(p, casa);
        } else if (sub.equals("vendi")) {
            double ricavo = Math.floor(dati.getDouble(casa + ".prezzo") * getConfig().getDouble("rivendita", 0.6));
            Scelte.conferma(p, "vendi casa", "cartello_venduto", Testo.t("vendi " + casa + "?", Testo.ORO),
                    List.of(Testo.t("ricevi " + Testo.euro(ricavo), Testo.VERDE)), "vendi", () -> {
                        if (!padrone(p, casa)) return;
                        dati.set(casa + ".padrone", null);
                        dati.set(casa + ".coinquilini", null);
                        salva();
                        aggiorna(casa);
                        base.banca().versa(p.getUniqueId(), ricavo);
                        p.sendMessage(Testo.msg("casa venduta: +" + Testo.euro(ricavo), Testo.VERDE));
                    });
        } else {
            Player t = a.length == 2 ? getServer().getPlayerExact(a[1]) : null;
            if (t == null || t.equals(p)) {
                p.sendMessage(Testo.msg("/casa " + sub + " <giocatore online>", Testo.GRIGIO));
                return;
            }
            List<String> con = dati.getStringList(casa + ".coinquilini");
            con.remove(t.getUniqueId().toString());
            if (sub.equals("invita")) con.add(t.getUniqueId().toString());
            dati.set(casa + ".coinquilini", con);
            salva();
            p.sendMessage(Testo.msg(sub.equals("invita") ? t.getName() + " ora puo' entrare in " + casa
                    : t.getName() + " non puo' piu' entrare in " + casa, Testo.VERDE));
        }
    }
}
