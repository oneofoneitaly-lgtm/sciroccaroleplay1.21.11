package me.adryh.hotel;

import me.adryh.base.BasePlugin;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Punti;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import me.adryh.tutorial.TutorialPlugin;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Color;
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
import org.bukkit.entity.Display;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.entity.TextDisplay;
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
import org.bukkit.util.Transformation;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.io.File;
import java.io.IOException;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.ArrayList;
import java.time.format.DateTimeFormatter;
import java.time.ZoneId;
import java.time.Instant;
import org.bukkit.entity.ItemDisplay;
import me.adryh.base.Scelte;

/**
 * Hotel: la reception (NPC) affitta le stanze a ore; gli appartamenti si prendono dalla loro porta per
 * qualche giorno. Ogni porta ha la sua scritta fissa e l'insegna dice dov'e' l'hotel - @Adryh01
 */
public final class HotelPlugin extends JavaPlugin implements Listener {
    private static final String RECEPTION = "reception", INSEGNA = "insegna";

    private BasePlugin base;
    private TutorialPlugin tutorial;
    private Punti punti;
    private File file;
    private YamlConfiguration dati;
    private NamespacedKey chiaveStanza;

    @Override
    public void onEnable() {
        getConfig().addDefault("prezzo-ora", 40);
        getConfig().addDefault("appartamento.prezzo", 250);
        getConfig().addDefault("appartamento.giorni", 5);
        getConfig().options().copyDefaults(true);
        saveConfig();
        base = BasePlugin.get();
        tutorial = JavaPlugin.getPlugin(TutorialPlugin.class);
        punti = new Punti(this, "reception.yml", this::crea);
        file = new File(getDataFolder(), "stanze.yml");
        dati = YamlConfiguration.loadConfiguration(file);
        chiaveStanza = new NamespacedKey(this, "stanza");
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getScheduler().runTaskTimer(this, this::controlla, 40L, 100L);
    }

    @Override
    public void onDisable() {
        punti.spegni();
    }

    private List<String> stanze() {
        ConfigurationSection s = dati.getConfigurationSection("stanze");
        if (s == null) return List.of();
        return s.getKeys(false).stream().sorted(Comparator.comparing((String k) -> appartamento(k))
                .thenComparingInt(k -> Integer.parseInt(appartamento(k) ? k.substring(1) : k))).toList();
    }

    private static boolean appartamento(String n) {
        return n.startsWith("a");
    }

    private static String nome(String n) {
        return appartamento(n) ? "appartamento " + n.substring(1) : "stanza " + n;
    }

    private int giorni() {
        return Math.max(1, getConfig().getInt("appartamento.giorni"));
    }

    private ConfigurationSection stanza(String n) {
        return dati.getConfigurationSection("stanze." + n);
    }

    private void salva() {
        try {
            dati.save(file);
        } catch (IOException e) {
            getLogger().warning("stanze.yml non salvato: " + e.getMessage());
        }
    }

    /** I punti: la reception (NPC) e le scritte sopra le porte. */
    private List<Entity> crea(String id, ConfigurationSection s) {
        Location l = punti.dove(id);
        if (RECEPTION.equals(s.getString("tipo"))) {
            Entity npc = tutorial.personaggio(l, "reception");
            npc.customName(Component.text("Elena", NamedTextColor.WHITE));
            Entity t = l.getWorld().spawn(l.clone().add(0, 2.35, 0), TextDisplay.class, d -> {
                d.text(Testo.t("reception", Testo.ORO).append(Component.newline()).append(Testo.t("affitta una stanza", NamedTextColor.WHITE)));
                d.setBillboard(Display.Billboard.CENTER);
            });
            return List.of(npc, t);
        }
        if (INSEGNA.equals(s.getString("tipo"))) return insegna(l);
        String n = s.getString("stanza");
        Component testo = scritta(n);
        return List.of(l.getWorld().spawn(l, TextDisplay.class, d -> {
            d.text(testo);
            d.setBillboard(Display.Billboard.FIXED);
            d.setBrightness(new Display.Brightness(15, 15));
            d.setShadowed(true);
            d.setDefaultBackground(false);
            d.setBackgroundColor(Color.fromARGB(150, 16, 20, 36));
            d.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(0.65f, 0.65f, 0.65f), new Quaternionf()));
        }));
    }

    /** La grande scritta "qui c'e' l'hotel": si legge da tutte e due le parti, con la chiave sopra. */
    private List<Entity> insegna(Location l) {
        Component testo = Component.text(" HOTEL ", Testo.ORO).decorate(TextDecoration.BOLD)
                .append(Component.newline()).append(Testo.t(" scirocca ", NamedTextColor.WHITE))
                .append(Component.newline()).append(Testo.t(" stanze e appartamenti ", Testo.AZZURRO))
                .append(Component.newline()).append(Testo.t(" ▼ l'hotel e' qui ▼ ", Testo.VERDE));
        List<Entity> out = new ArrayList<>();
        for (float giro : new float[]{0, 180}) {
            Location faccia = l.clone();
            faccia.setYaw(l.getYaw() + giro);
            out.add(l.getWorld().spawn(faccia, TextDisplay.class, d -> {
                d.text(testo);
                d.setBillboard(Display.Billboard.FIXED);
                d.setBrightness(new Display.Brightness(15, 15));
                d.setShadowed(true);
                d.setDefaultBackground(false);
                d.setBackgroundColor(Color.fromARGB(0, 0, 0, 0));
                d.setViewRange(2f);
                d.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(2.4f, 2.4f, 2.4f), new Quaternionf()));
            }));
        }
        out.add(l.getWorld().spawn(l.clone().add(0, 3.2, 0), ItemDisplay.class, d -> {
            d.setItemStack(Oggetti.icona("chiave_hotel", null));
            d.setBrightness(new Display.Brightness(15, 15));
            d.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(1.4f, 1.4f, 1.4f), new Quaternionf()));
        }));
        return out;
    }

    private Component scritta(String n) {
        ConfigurationSection s = stanza(n);
        Component titolo = Component.text(" " + Testo.sc(nome(n)) + " ", Testo.ORO).decorate(TextDecoration.BOLD);
        if (s == null) return titolo;
        Component sotto;
        if (s.getString("ospite") == null) {
            sotto = appartamento(n)
                    ? Testo.t(" libero - " + (int) prezzo(n) + " € per " + giorni() + " giorni ", Testo.VERDE)
                            .append(Component.newline()).append(Testo.t(" clicca la porta ", NamedTextColor.WHITE))
                    : Testo.t(" libera - " + (int) prezzo(n) + " € l'ora ", Testo.VERDE);
        } else if (appartamento(n)) {
            sotto = Testo.t(" di " + s.getString("nome") + " ", Testo.ROSSO).append(Component.newline())
                    .append(Testo.t(" scade il " + data(s.getLong("scade")) + " ", NamedTextColor.WHITE));
        } else {
            sotto = Testo.t(" occupata da " + s.getString("nome") + " ", Testo.ROSSO);
        }
        return titolo.append(Component.newline()).append(sotto);
    }

    private static String data(long quando) {
        return DateTimeFormatter.ofPattern("dd/MM HH:mm").format(Instant.ofEpochMilli(quando).atZone(ZoneId.of("Europe/Rome")));
    }

    /** Euro l'ora per le stanze, euro per tutto il periodo per gli appartamenti. */
    private double prezzo(String n) {
        return stanza(n).getDouble("prezzo", getConfig().getDouble(appartamento(n) ? "appartamento.prezzo" : "prezzo-ora"));
    }

    private String punto(String n) {
        for (String id : punti.tutti()) {
            if (n.equals(punti.dati(id).getString("stanza"))) return id;
        }
        return null;
    }

    private void aggiorna(String n) {
        String id = punto(n);
        if (id != null) punti.rinfresca(id);
    }

    private Block porta(String n) {
        ConfigurationSection s = stanza(n);
        var mondo = getServer().getWorld(s.getString("mondo", ""));
        return mondo == null ? null : mondo.getBlockAt(s.getInt("x"), s.getInt("y"), s.getInt("z"));
    }

    /** La stanza di quella porta (una delle due meta'). */
    private String di(Block b) {
        if (!Tag.DOORS.isTagged(b.getType())) return null;
        if (((Door) b.getBlockData()).getHalf() == Bisected.Half.TOP) b = b.getRelative(BlockFace.DOWN);
        for (String n : stanze()) {
            if (b.equals(porta(n))) return n;
        }
        return null;
    }

    /** La stanza (o l'appartamento) di quel giocatore. */
    private String sua(UUID chi, boolean app) {
        for (String n : stanze()) {
            if (appartamento(n) == app && chi.toString().equals(stanza(n).getString("ospite"))) return n;
        }
        return null;
    }

    // ------------------------------------------------------------------ staff

    @Override
    public boolean onCommand(CommandSender sender, Command cmd, String label, String[] a) {
        if (!(sender instanceof Player p)) return true;
        String sub = a.length > 0 ? a[0].toLowerCase() : "";
        // "3" e' la stanza 3, "a3" l'appartamento 3
        String n = null;
        if (a.length > 1 && a[1].matches("[aA]?\\d{1,4}")) {
            boolean app = sub.equals("appartamento") || a[1].toLowerCase().startsWith("a");
            n = (app ? "a" : "") + Integer.parseInt(a[1].replaceAll("\\D", ""));
        }
        if (sub.equals("reception")) {
            Location l = p.getLocation();
            l.setYaw(Math.round((l.getYaw() + 180f) / 45f) * 45f);
            punti.nuovo(RECEPTION, l, Map.of());
            dillo(p, "reception piazzata", true);
        } else if ((sub.equals("stanza") || sub.equals("appartamento")) && n != null) {
            registra(p, n, a.length > 2 && a[2].matches("\\d{1,5}") ? Integer.parseInt(a[2]) : 0);
        } else if (sub.equals("libera") && n != null && stanza(n) != null) {
            libera(n, "la tua stanza e' stata liberata dallo staff");
            dillo(p, nome(n) + ": liberato", true);
        } else if (sub.equals("togli") && n != null && stanza(n) != null) {
            String id = punto(n);
            if (id != null) punti.togli(id);
            dati.set("stanze." + n, null);
            salva();
            dillo(p, nome(n) + ": rimosso", true);
        } else if (sub.equals("insegna")) {
            Location l = p.getLocation().add(0, 3, 0);
            l.setYaw(Math.round((l.getYaw() + 180f) / 45f) * 45f);
            l.setPitch(0);
            punti.nuovo(INSEGNA, l, Map.of());
            dillo(p, "insegna dell'hotel piazzata", true);
        } else if (sub.equals("togli") && a.length == 2 && (a[1].equals(RECEPTION) || a[1].equals(INSEGNA))) {
            String id = punti.vicino(p.getLocation(), 8, a[1]::equals);
            if (id != null) punti.togli(id);
            dillo(p, id == null ? "niente da togliere qui vicino" : a[1] + " rimossa", id != null);
        } else if (sub.equals("lista")) {
            StringBuilder out = new StringBuilder("stanze: ");
            for (String k : stanze()) out.append(k).append(stanza(k).getString("ospite") == null ? " (libera) " : " (" + stanza(k).getString("nome") + ") ");
            dillo(p, out.toString(), true);
        } else {
            p.sendMessage(Testo.msg("/hotel reception | insegna | stanza <numero> [euro l'ora]", Testo.GRIGIO));
            p.sendMessage(Testo.msg("/hotel appartamento <numero> [euro] (guardando la porta)", Testo.GRIGIO));
            p.sendMessage(Testo.msg("/hotel libera <numero|a1> | togli <numero|a1|reception|insegna> | lista", Testo.GRIGIO));
        }
        return true;
    }

    private static void dillo(Player p, String s, boolean bene) {
        p.sendMessage(Testo.msg(s, bene ? Testo.VERDE : Testo.ROSSO));
    }

    /** Il lato di chi registra e' il corridoio: li' va la scritta, dall'altra parte c'e' la stanza. */
    private void registra(Player p, String n, int prezzo) {
        Block b = p.getTargetBlockExact(5);
        if (b == null || !Tag.DOORS.isTagged(b.getType())) {
            dillo(p, "guarda la porta della stanza (da fuori)", false);
            return;
        }
        Door porta = (Door) b.getBlockData();
        if (porta.getHalf() == Bisected.Half.TOP) b = b.getRelative(BlockFace.DOWN);
        BlockFace f = porta.getFacing();
        double dx = p.getLocation().getX() - (b.getX() + 0.5), dz = p.getLocation().getZ() - (b.getZ() + 0.5);
        if (dx * f.getModX() + dz * f.getModZ() < 0) f = f.getOppositeFace();
        String vecchio = punto(n);
        if (vecchio != null) punti.togli(vecchio);
        ConfigurationSection s = dati.createSection("stanze." + n);
        s.set("mondo", b.getWorld().getName());
        s.set("x", b.getX());
        s.set("y", b.getY());
        s.set("z", b.getZ());
        s.set("nx", f.getModX());
        s.set("nz", f.getModZ());
        if (prezzo > 0) s.set("prezzo", prezzo);
        salva();
        // sopra la porta, appena fuori dal muro, rivolta verso il corridoio
        Location l = b.getLocation().add(0.5 + f.getModX() * 0.55, 2.1, 0.5 + f.getModZ() * 0.55);
        l.setYaw((float) Math.toDegrees(Math.atan2(-f.getModX(), f.getModZ())));
        punti.nuovo("porta", l, Map.of("stanza", n));
        dillo(p, nome(n) + ": pronto", true);
    }

    // ------------------------------------------------------------------ reception

    @EventHandler
    public void onClick(PlayerInteractEntityEvent e) {
        String id = punti.di(e.getRightClicked());
        if (id == null) return;
        e.setCancelled(true);
        Player p = e.getPlayer();
        if (e.getHand() != EquipmentSlot.HAND || Stati.legato(p) || tutorial.parlando(p)
                || !RECEPTION.equals(punti.dati(id).getString("tipo"))) return;
        String mia = sua(p.getUniqueId(), false);
        List<String> righe = mia == null ? List.of("Benvenuto in hotel!", "Le serve una stanza?")
                : List.of("Bentornato! La sua stanza e' la " + mia + ".", "Posso fare qualcosa?");
        tutorial.dialogo(p, "reception", righe, true, si -> {
            if (!si) return;
            if (sua(p.getUniqueId(), false) == null) durate(p, false);
            else mia(p);
        });
    }

    private void durate(Player p, boolean prolunga) {
        String mia = sua(p.getUniqueId(), false);
        String n = prolunga ? mia : stanze().stream().filter(k -> !appartamento(k) && stanza(k).getString("ospite") == null).findFirst().orElse(null);
        if (n == null) {
            dillo(p, "mi dispiace, l'hotel e' pieno", false);
            return;
        }
        Menu m = new Menu("hotel", prolunga ? "prolunga" : "stanza " + n);
        m.metti(4, Oggetti.icona("chiave_hotel", Testo.t("stanza " + n, Testo.ORO),
                Testo.t((int) prezzo(n) + " € l'ora", Testo.GRIGIO)));
        Object[][] scelte = {{"ora", 1, 1.0, "1 ora"}, {"treore", 3, 2.7, "3 ore"}, {"giorno", 24, 15.0, "1 giorno"}};
        for (Object[] s : scelte) {
            double costo = Math.round(prezzo(n) * (double) s[2]);
            for (int c : m.zona((String) s[0])) {
                m.metti(c, Oggetti.vuoto(Testo.t((String) s[3], Testo.ORO), Testo.n(Testo.euro(costo), Testo.VERDE)),
                        t -> affitta(p, n, (int) s[1], costo, prolunga));
            }
        }
        m.apri(p);
    }

    private void affitta(Player p, String n, int ore, double costo, boolean prolunga) {
        p.closeInventory();
        ConfigurationSection s = stanza(n);
        String me = p.getUniqueId().toString();
        boolean miaGia = s != null && me.equals(s.getString("ospite"));
        if (s == null || (prolunga ? !miaGia : s.getString("ospite") != null || sua(p.getUniqueId(), false) != null)) {
            dillo(p, "la stanza non e' piu' disponibile, riprova", false);
            return;
        }
        if (!base.banca().preleva(p.getUniqueId(), costo)) {
            dillo(p, "non ha abbastanza soldi in banca", false);
            return;
        }
        long da = prolunga ? Math.max(System.currentTimeMillis(), s.getLong("scade")) : System.currentTimeMillis();
        s.set("ospite", me);
        s.set("nome", p.getName());
        s.set("scade", da + ore * 3_600_000L);
        if (!prolunga) s.set("codice", UUID.randomUUID().toString().substring(0, 8));
        s.set("avvisato", null);
        salva();
        aggiorna(n);
        base.fatture().scontrinoDiretto(p, "Hotel Scirocca", "Stanza " + n + " (" + ore + "h)", costo, List.of());
        if (!prolunga) daiChiave(p, n);
        dillo(p, prolunga ? "soggiorno prolungato" : "la sua stanza e' la " + n + ". buon soggiorno!", true);
        p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.2f);
    }

    private String chiaveDi(ItemStack i) {
        return i == null || !i.hasItemMeta() ? null : i.getItemMeta().getPersistentDataContainer().get(chiaveStanza, PersistentDataType.STRING);
    }

    private String codice(String n) {
        return n + ":" + stanza(n).getString("codice", "");
    }

    private void daiChiave(Player p, String n) {
        String codice = codice(n);
        for (ItemStack i : p.getInventory().getContents()) {
            if (codice.equals(chiaveDi(i))) return;
        }
        ItemStack i = Oggetti.icona("chiave_hotel", Testo.t("chiave " + nome(n), Testo.ORO), Testo.t("hotel scirocca", Testo.GRIGIO));
        ItemMeta m = i.getItemMeta();
        m.getPersistentDataContainer().set(chiaveStanza, PersistentDataType.STRING, codice);
        i.setItemMeta(m);
        p.getInventory().addItem(i).values().forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
    }

    // ------------------------------------------------------------------ appartamenti

    /** Dalla porta: affitto (o rinnovo) per tutto il periodo. */
    private void offri(Player p, String n) {
        boolean rinnovo = p.getUniqueId().toString().equals(stanza(n).getString("ospite"));
        double costo = prezzo(n);
        Scelte.conferma(p, rinnovo ? "rinnova" : "affitta", "chiave_hotel", Testo.t(nome(n), Testo.ORO),
                List.of(Testo.n(Testo.euro(costo), Testo.VERDE), Testo.t("per " + giorni() + " giorni, poi scade", Testo.GRIGIO)),
                rinnovo ? "rinnova" : "affitta", () -> affittaAppartamento(p, n, costo, rinnovo));
    }

    private void affittaAppartamento(Player p, String n, double costo, boolean rinnovo) {
        ConfigurationSection s = stanza(n);
        String me = p.getUniqueId().toString();
        if (s == null || (rinnovo ? !me.equals(s.getString("ospite")) : s.getString("ospite") != null)) {
            dillo(p, "l'appartamento non e' piu' disponibile", false);
            return;
        }
        if (!rinnovo && sua(p.getUniqueId(), true) != null) {
            dillo(p, "hai gia' un appartamento", false);
            return;
        }
        if (!base.banca().preleva(p.getUniqueId(), costo)) {
            dillo(p, "non hai abbastanza soldi in banca", false);
            return;
        }
        long da = rinnovo ? Math.max(System.currentTimeMillis(), s.getLong("scade")) : System.currentTimeMillis();
        s.set("ospite", me);
        s.set("nome", p.getName());
        s.set("scade", da + giorni() * 86_400_000L);
        s.set("avvisato", null);
        if (!rinnovo) s.set("codice", UUID.randomUUID().toString().substring(0, 8));
        salva();
        aggiorna(n);
        base.fatture().scontrinoDiretto(p, "Hotel Scirocca", nome(n) + " (" + giorni() + " giorni)", costo, List.of());
        if (!rinnovo) daiChiave(p, n);
        dillo(p, nome(n) + " tuo fino al " + data(s.getLong("scade")), true);
        p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.2f);
    }

    private void mia(Player p) {
        String n = sua(p.getUniqueId(), false);
        if (n == null) return;
        long minuti = Math.max(0, (stanza(n).getLong("scade") - System.currentTimeMillis()) / 60_000);
        Menu m = new Menu("hotel_mia", "stanza " + n);
        m.metti(4, Oggetti.icona("chiave_hotel", Testo.t("stanza " + n, Testo.ORO),
                Testo.t("restano " + minuti / 60 + " ore e " + minuti % 60 + " minuti", Testo.GRIGIO)));
        for (int c : m.zona("prolunga")) m.metti(c, Oggetti.vuoto(Testo.t("prolunga", Testo.VERDE)), t -> durate(p, true));
        for (int c : m.zona("chiave")) {
            m.metti(c, Oggetti.vuoto(Testo.t("rifai la chiave", Testo.ORO)), t -> {
                p.closeInventory();
                daiChiave(p, n);
            });
        }
        for (int c : m.zona("lascia")) {
            m.metti(c, Oggetti.vuoto(Testo.t("lascia la stanza", Testo.ROSSO)), t -> {
                p.closeInventory();
                libera(n, "check-out fatto, a presto!");
            });
        }
        m.apri(p);
    }

    private void libera(String n, String avviso) {
        ConfigurationSection s = stanza(n);
        String ospite = s.getString("ospite");
        s.set("ospite", null);
        s.set("nome", null);
        s.set("scade", null);
        s.set("avvisato", null);
        salva();
        aggiorna(n);
        Block b = porta(n);
        if (b != null && Tag.DOORS.isTagged(b.getType())) apri(b, false);
        Player p = ospite == null ? null : getServer().getPlayer(UUID.fromString(ospite));
        if (p == null) return;
        dillo(p, avviso, true);
        for (ItemStack i : p.getInventory().getContents()) {
            String chiave = chiaveDi(i);
            if (chiave != null && chiave.startsWith(n + ":")) i.setAmount(0);
        }
    }

    private void controlla() {
        long ora = System.currentTimeMillis();
        for (String n : stanze()) {
            ConfigurationSection s = stanza(n);
            String ospite = s.getString("ospite");
            if (ospite == null) continue;
            long resta = s.getLong("scade") - ora;
            if (resta <= 0) {
                libera(n, "affitto scaduto: " + nome(n));
            } else if (resta < (appartamento(n) ? 86_400_000L : 5 * 60_000L) && !s.getBoolean("avvisato")) {
                Player p = getServer().getPlayer(UUID.fromString(ospite));
                if (p == null) continue;
                s.set("avvisato", true);
                salva();
                dillo(p, appartamento(n) ? nome(n) + " scade domani: rinnovalo dalla porta (accovacciato + destro)"
                        : nome(n) + " scade tra 5 minuti", false);
            }
        }
    }

    // ------------------------------------------------------------------ porte

    private static void apri(Block b, boolean aperta) {
        Door d = (Door) b.getBlockData();
        if (d.isOpen() == aperta) return;
        d.setOpen(aperta);
        b.setBlockData(d, true);
        b.getWorld().playSound(b.getLocation(), aperta ? Sound.BLOCK_IRON_DOOR_OPEN : Sound.BLOCK_IRON_DOOR_CLOSE, 1f, 1f);
    }

    @EventHandler
    public void onPorta(PlayerInteractEvent e) {
        if (e.getAction() != Action.RIGHT_CLICK_BLOCK) return;
        Block b = e.getClickedBlock();
        String n = di(b);
        if (n == null) return;
        Player p = e.getPlayer();
        ConfigurationSection s = stanza(n);
        Block sotto = porta(n);
        // da dentro si esce sempre
        double lato = (p.getLocation().getX() - (sotto.getX() + 0.5)) * s.getInt("nx")
                + (p.getLocation().getZ() - (sotto.getZ() + 0.5)) * s.getInt("nz");
        boolean puo = !Stati.legato(p) && (p.getUniqueId().toString().equals(s.getString("ospite"))
                || s.getString("ospite") != null && codice(n).equals(chiaveDi(p.getInventory().getItemInMainHand()))
                || lato < 0 || base.staff(p) && p.isSneaking());
        // appartamento: da fuori, se e' libero si affitta; il padrone accovacciato lo rinnova
        if (appartamento(n) && lato >= 0 && !Stati.legato(p)) {
            boolean libero = s.getString("ospite") == null;
            boolean mio = p.getUniqueId().toString().equals(s.getString("ospite"));
            if (libero && !(base.staff(p) && p.isSneaking()) || mio && p.isSneaking()) {
                e.setCancelled(true);
                if (e.getHand() == EquipmentSlot.HAND) offri(p, n);
                return;
            }
        }
        if (!puo) {
            e.setUseInteractedBlock(Event.Result.DENY);
            e.setUseItemInHand(Event.Result.DENY);
            if (e.getHand() == EquipmentSlot.HAND) {
                p.sendActionBar(Testo.t(s.getString("ospite") == null ? "chiusa: chiedi alla reception" : "occupata", Testo.ROSSO));
                p.playSound(b.getLocation(), Sound.BLOCK_CHEST_LOCKED, 1f, 1f);
            }
            return;
        }
        // la porta di ferro non si apre a mano: la apriamo noi
        if (b.getType() == Material.IRON_DOOR && e.getHand() == EquipmentSlot.HAND) {
            e.setCancelled(true);
            apri(sotto, !((Door) sotto.getBlockData()).isOpen());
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
}
