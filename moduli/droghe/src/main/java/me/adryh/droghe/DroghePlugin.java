package me.adryh.droghe;

import io.papermc.paper.event.player.PrePlayerAttackEntityEvent;
import me.adryh.base.BasePlugin;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Punti;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import me.adryh.base.Utensili;
import me.adryh.tutorial.TutorialPlugin;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Interaction;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;
import org.bukkit.scheduler.BukkitRunnable;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;

/**
 * Piantine 3D da coltivare, campi, tavolo da lavoro e spacciatore (tutto di fantasia, per il roleplay).
 * Le forze dell'ordine possono sradicare le piante e vengono avvisate di certe vendite - @Adryh01
 */
public final class DroghePlugin extends JavaPlugin implements Listener {
    private static final List<String> SPECIE = List.of("erba", "coca", "funghi");
    private static final Set<Material> TERRA = Set.of(Material.GRASS_BLOCK, Material.DIRT, Material.COARSE_DIRT,
            Material.ROOTED_DIRT, Material.FARMLAND, Material.PODZOL, Material.MOSS_BLOCK, Material.MUD, Material.MYCELIUM);
    private static final String[] FASI = {"germoglio", "sta crescendo", "pronta"};

    private BasePlugin base;
    private TutorialPlugin tutorial;
    private Punti punti;
    private final Map<UUID, Long> attesa = new HashMap<>();

    @Override
    public void onEnable() {
        getConfig().addDefault("minuti-per-fase", 8);
        getConfig().addDefault("vendita.erba", 60);
        getConfig().addDefault("vendita.coca", 150);
        getConfig().addDefault("vendita.funghi", 90);
        getConfig().addDefault("probabilita-segnalazione", 0.2);
        getConfig().options().copyDefaults(true);
        saveConfig();
        base = BasePlugin.get();
        tutorial = JavaPlugin.getPlugin(TutorialPlugin.class);
        punti = new Punti(this, "droghe.yml", this::crea);
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getScheduler().runTaskTimer(this, this::cresci, 100L, 100L);
    }

    @Override
    public void onDisable() {
        punti.spegni();
    }

    private long fase() {
        return (long) (getConfig().getDouble("minuti-per-fase") * 60_000);
    }

    // ------------------------------------------------------------------ cosa si vede

    private static ItemStack modello(String nome) {
        ItemStack i = new ItemStack(Material.PAPER);
        ItemMeta m = i.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", nome));
        i.setItemMeta(m);
        return i;
    }

    private static ItemDisplay display(Location l, String nome) {
        // il centro del modello sta mezzo blocco sopra la base
        return l.getWorld().spawn(l.clone().add(0, 0.5, 0), ItemDisplay.class, d -> d.setItemStack(modello(nome)));
    }

    private static Interaction zona(Location l, float largo, float alto) {
        return l.getWorld().spawn(l, Interaction.class, i -> {
            i.setInteractionWidth(largo);
            i.setInteractionHeight(alto);
            i.setResponsive(true);
        });
    }

    private List<Entity> crea(String id, ConfigurationSection s) {
        Location l = punti.dove(id);
        return switch (s.getString("tipo", "")) {
            case "pianta" -> {
                int stadio = s.getInt("stadio");
                yield List.of(display(l, "pianta_" + s.getString("specie") + "_" + stadio),
                        zona(l, 0.8f, new float[]{0.5f, 1.1f, 1.7f}[stadio]));
            }
            case "tavolo" -> List.of(display(l, "tavolo_droghe"), zona(l, 1.4f, 1.1f));
            default -> {
                Entity npc = tutorial.personaggio(l, "informatore");
                npc.customName(Component.text("Tony", NamedTextColor.WHITE));
                yield List.of(npc);
            }
        };
    }

    private void cresci() {
        long ora = System.currentTimeMillis();
        for (String id : punti.tutti()) {
            ConfigurationSection s = punti.dati(id);
            if (s == null || !"pianta".equals(s.getString("tipo")) || s.getInt("stadio") >= 2) continue;
            // le piante dei campi non hanno bisogno di acqua
            boolean campo = "campo".equals(s.getString("padrone"));
            if ((campo || s.getBoolean("acqua")) && ora >= s.getLong("prossimo")) {
                s.set("stadio", s.getInt("stadio") + 1);
                s.set("acqua", false);
                if (campo) s.set("prossimo", ora + fase());
                punti.rinfresca(id);
            }
        }
    }

    // ------------------------------------------------------------------ staff

    @Override
    public boolean onCommand(CommandSender sender, Command cmd, String label, String[] a) {
        if (!(sender instanceof Player p)) return true;
        String sub = a.length > 0 ? a[0].toLowerCase() : "";
        Location l = p.getLocation();
        float verso = Math.round((l.getYaw() + 180f) / 90f) * 90f;
        if (sub.equals("spaccio")) {
            l.setYaw(verso);
            punti.nuovo("spaccio", l, Map.of());
            dillo(p, "spacciatore piazzato", Testo.VERDE);
        } else if (sub.equals("tavolo")) {
            Location t = l.getBlock().getLocation().add(0.5, 0, 0.5);
            t.setYaw(verso);
            punti.nuovo("tavolo", t, Map.of());
            dillo(p, "tavolo da lavoro piazzato", Testo.VERDE);
        } else if (sub.equals("campo") && a.length >= 2 && SPECIE.contains(a[1].toLowerCase())) {
            int lato = 5;
            if (a.length == 3 && a[2].matches("\\d{1,2}")) lato = Math.max(2, Math.min(12, Integer.parseInt(a[2])));
            int messe = campo(l.getBlock(), a[1].toLowerCase(), lato);
            dillo(p, "campo creato: " + messe + " piante (serve terra sotto)", messe > 0 ? Testo.VERDE : Testo.ROSSO);
        } else if (sub.equals("togli")) {
            int n = 0;
            for (String id : punti.tutti()) {
                Location q = punti.dove(id);
                if (q != null && q.getWorld().equals(l.getWorld()) && q.distanceSquared(l) <= 36) {
                    punti.togli(id);
                    n++;
                }
            }
            dillo(p, "tolte " + n + " cose entro 6 blocchi", Testo.VERDE);
        } else {
            dillo(p, "/droghe spaccio | tavolo | campo <erba|coca|funghi> [lato] | togli", Testo.GRIGIO);
        }
        return true;
    }

    private static void dillo(Player p, String s, net.kyori.adventure.text.format.TextColor c) {
        p.sendMessage(Testo.msg(s, c));
    }

    /** Un quadrato di piante gia' pronte, a file alterne, davanti a chi lo chiede. */
    private int campo(Block centro, String specie, int lato) {
        int messe = 0;
        for (int x = 0; x < lato; x++) {
            for (int z = 0; z < lato; z += 2) {
                Block aria = centro.getRelative(x - lato / 2, 0, z - lato / 2);
                if (!TERRA.contains(aria.getRelative(BlockFace.DOWN).getType()) || !aria.isReplaceable()) continue;
                Location l = aria.getLocation().add(0.5, 0, 0.5);
                if (punti.vicino(l, 0.7, "pianta"::equals) != null) continue;
                aria.setType(Material.AIR);
                punti.nuovo("pianta", l, Map.of("specie", specie, "stadio", 2, "padrone", "campo"));
                messe++;
            }
        }
        return messe;
    }

    // ------------------------------------------------------------------ seminare e usare

    @EventHandler
    public void onTerra(PlayerInteractEvent e) {
        if (e.getHand() != EquipmentSlot.HAND || Stati.legato(e.getPlayer())) return;
        if (e.getAction() != Action.RIGHT_CLICK_BLOCK && e.getAction() != Action.RIGHT_CLICK_AIR) return;
        Player p = e.getPlayer();
        String cosa = Oggetti.tipo(e.getItem());
        if (cosa == null) return;
        if (cosa.startsWith("dose_")) {
            e.setCancelled(true);
            usa(p, cosa.substring(5), e.getItem());
        } else if (cosa.startsWith("semi_")) {
            e.setCancelled(true);
            Block b = e.getClickedBlock();
            if (b == null || e.getBlockFace() != BlockFace.UP || !TERRA.contains(b.getType())
                    || !b.getRelative(BlockFace.UP).getType().isAir()) {
                p.sendActionBar(Testo.t("si pianta sulla terra libera", Testo.ROSSO));
                return;
            }
            Location l = b.getLocation().add(0.5, b.getType() == Material.FARMLAND ? 0.9375 : 1, 0.5);
            if (punti.vicino(l, 0.8, "pianta"::equals) != null) return;
            punti.nuovo("pianta", l, Map.of("specie", cosa.substring(5), "stadio", 0, "padrone", p.getUniqueId().toString()));
            if (p.getGameMode() != GameMode.CREATIVE) e.getItem().setAmount(e.getItem().getAmount() - 1);
            p.getWorld().playSound(l, Sound.ITEM_CROP_PLANT, 1f, 1f);
            p.sendActionBar(Testo.t("piantata: ora annaffiala", Testo.VERDE));
        }
    }

    private void usa(Player p, String specie, ItemStack dose) {
        long ora = System.currentTimeMillis();
        if (ora < attesa.getOrDefault(p.getUniqueId(), 0L)) return;
        attesa.put(p.getUniqueId(), ora + 30_000);
        dose.setAmount(dose.getAmount() - 1);
        effetto(p, PotionEffectType.NAUSEA, 8, 0);
        switch (specie) {
            case "erba" -> effetto(p, PotionEffectType.SLOWNESS, 20, 0);
            case "coca" -> effetto(p, PotionEffectType.SPEED, 20, 1);
            default -> effetto(p, PotionEffectType.NIGHT_VISION, 25, 0);
        }
        getServer().getScheduler().runTaskLater(this, () -> {
            if (p.isOnline()) effetto(p, PotionEffectType.WEAKNESS, 30, 0);
        }, 20L * 22);
        p.playSound(p.getLocation(), Sound.ENTITY_PLAYER_BREATH, 1f, 0.7f);
        p.sendActionBar(Testo.t("ti gira la testa...", Testo.GRIGIO));
    }

    private static void effetto(Player p, PotionEffectType tipo, int secondi, int forza) {
        p.addPotionEffect(new PotionEffect(tipo, secondi * 20, forza));
    }

    // ------------------------------------------------------------------ piante, tavolo, spacciatore

    @EventHandler
    public void onClick(PlayerInteractEntityEvent e) {
        Player p = e.getPlayer();
        String id = punti.di(e.getRightClicked());
        if (id == null) return;
        e.setCancelled(true);
        if (e.getHand() != EquipmentSlot.HAND || Stati.legato(p)) return;
        ConfigurationSection s = punti.dati(id);
        switch (s.getString("tipo", "")) {
            case "pianta" -> pianta(p, id, s);
            case "tavolo" -> tavolo(p, punti.dove(id));
            default -> {
                if (!tutorial.parlando(p)) {
                    tutorial.dialogo(p, "informatore", List.of("Psst... abbassa la voce.", "Compro e vendo. Ci stai?"), true, si -> {
                        if (si) spaccio(p);
                    });
                }
            }
        }
    }

    private void pianta(Player p, String id, ConfigurationSection s) {
        ItemStack mano = p.getInventory().getItemInMainHand();
        String cosa = Oggetti.tipo(mano);
        int stadio = s.getInt("stadio");
        String specie = s.getString("specie");
        Location l = punti.dove(id);
        boolean secchio = mano.getType() == Material.WATER_BUCKET;
        if (stadio < 2 && ("annaffiatoio".equals(cosa) || secchio)) {
            if (s.getBoolean("acqua") || "campo".equals(s.getString("padrone"))) {
                p.sendActionBar(Testo.t("la terra e' gia' bagnata", Testo.AZZURRO));
                return;
            }
            s.set("acqua", true);
            s.set("prossimo", System.currentTimeMillis() + fase());
            punti.salva();
            l.getWorld().spawnParticle(Particle.SPLASH, l.clone().add(0, 0.5, 0), 30, 0.25, 0.2, 0.25);
            p.getWorld().playSound(l, Sound.ENTITY_GENERIC_SPLASH, 0.6f, 1.4f);
            p.sendActionBar(Testo.t("annaffiata", Testo.VERDE));
        } else if (stadio == 2 && "coltello".equals(cosa)) {
            int quanti = ThreadLocalRandom.current().nextInt(2, 5);
            dai(p, Utensili.di("raccolto_" + specie, quanti));
            p.getWorld().playSound(l, Sound.BLOCK_CROP_BREAK, 1f, 1f);
            if ("campo".equals(s.getString("padrone"))) {
                s.set("stadio", 0);
                s.set("prossimo", System.currentTimeMillis() + fase());
                punti.rinfresca(id);
            } else {
                punti.togli(id);
                if (ThreadLocalRandom.current().nextBoolean()) dai(p, Utensili.di("semi_" + specie, 1));
            }
        } else if (stadio == 2) {
            p.sendActionBar(Testo.t("pronta: tagliala col coltello", Testo.VERDE));
        } else {
            String stato = s.getBoolean("acqua") || "campo".equals(s.getString("padrone")) ? "" : " - ha sete";
            p.sendActionBar(Testo.t(FASI[stadio] + stato, stato.isEmpty() ? Testo.VERDE : Testo.ORO));
        }
    }

    private static void dai(Player p, ItemStack i) {
        p.getInventory().addItem(i).values().forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
    }

    private static int quanti(Player p, String tipo) {
        int n = 0;
        for (ItemStack i : p.getInventory().getStorageContents()) {
            if (tipo.equals(Oggetti.tipo(i))) n += i.getAmount();
        }
        return n;
    }

    private static void consuma(Player p, String tipo, int n) {
        for (ItemStack i : p.getInventory().getStorageContents()) {
            if (n <= 0) return;
            if (!tipo.equals(Oggetti.tipo(i))) continue;
            int presi = Math.min(n, i.getAmount());
            i.setAmount(i.getAmount() - presi);
            n -= presi;
        }
    }

    /** Due raccolti e una bustina vuota diventano una dose. */
    private void tavolo(Player p, Location dove) {
        String cosa = Oggetti.tipo(p.getInventory().getItemInMainHand());
        if (cosa == null || !cosa.startsWith("raccolto_")) {
            p.sendActionBar(Testo.t("tieni in mano cio' che hai raccolto", Testo.ORO));
            return;
        }
        String specie = cosa.substring(9);
        if (quanti(p, cosa) < 2 || quanti(p, "bustina_vuota") < 1) {
            p.sendActionBar(Testo.t("servono 2 raccolti e 1 bustina vuota", Testo.ROSSO));
            return;
        }
        if (attesa.getOrDefault(p.getUniqueId(), 0L) > System.currentTimeMillis()) return;
        attesa.put(p.getUniqueId(), System.currentTimeMillis() + 4_000);
        new BukkitRunnable() {
            int passo;

            @Override
            public void run() {
                if (!p.isOnline() || p.getLocation().distanceSquared(dove) > 9) {
                    cancel();
                } else if (passo++ < 16) {
                    int pieni = passo * 20 / 16;
                    p.sendActionBar(Testo.n("▮".repeat(pieni), Testo.VERDE).append(Testo.n("▮".repeat(20 - pieni), NamedTextColor.DARK_GRAY)));
                    if (passo % 4 == 0) p.getWorld().playSound(dove, Sound.ITEM_BUNDLE_INSERT, 1f, 1f);
                } else {
                    cancel();
                    if (quanti(p, cosa) < 2 || quanti(p, "bustina_vuota") < 1) return;
                    consuma(p, cosa, 2);
                    consuma(p, "bustina_vuota", 1);
                    dai(p, Utensili.di("dose_" + specie, 1));
                    p.sendActionBar(Testo.t("confezionata", Testo.VERDE));
                }
            }
        }.runTaskTimer(this, 0L, 5L);
    }

    private void spaccio(Player p) {
        Menu m = new Menu("spaccio", "affari");
        m.metti(13, Oggetti.icona("btn_info", Testo.t("solo contanti", Testo.ORO),
                Testo.t("compro le bustine, vendo semi", Testo.GRIGIO)));
        for (int c : m.zona("compra")) m.metti(c, Oggetti.vuoto(Testo.t("compra semi e bustine", Testo.VERDE)), t -> compra(p));
        for (int c : m.zona("vendi")) m.metti(c, Oggetti.vuoto(Testo.t("vendi tutte le tue bustine", Testo.ORO)), t -> vendi(p));
        m.apri(p);
    }

    private void compra(Player p) {
        Menu m = new Menu("negozio", "merce");
        List<Integer> posti = m.zona("elenco");
        String[][] voci = {{"semi_erba", "30"}, {"semi_coca", "80"}, {"semi_funghi", "50"}, {"bustina_vuota", "5"}};
        for (int i = 0; i < voci.length; i++) {
            String id = voci[i][0];
            int prezzo = Integer.parseInt(voci[i][1]);
            ItemStack mostra = Utensili.di(id, 1);
            ItemMeta meta = mostra.getItemMeta();
            List<Component> righe = new ArrayList<>(meta.lore());
            righe.add(Testo.n(Testo.euro(prezzo) + " in contanti", Testo.ORO));
            meta.lore(righe);
            mostra.setItemMeta(meta);
            m.metti(posti.get(i), mostra, c -> {
                if (!base.contanti().togli(p.getUniqueId(), prezzo)) {
                    dillo(p, "servono contanti (banconote)", Testo.ROSSO);
                    return;
                }
                dai(p, Utensili.di(id, 1));
                p.playSound(p.getLocation(), Sound.ENTITY_VILLAGER_YES, 1f, 0.8f);
            });
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private void vendi(Player p) {
        p.closeInventory();
        int totale = 0;
        for (String specie : SPECIE) {
            int n = quanti(p, "dose_" + specie);
            consuma(p, "dose_" + specie, n);
            totale += n * getConfig().getInt("vendita." + specie);
        }
        if (totale <= 0) {
            dillo(p, "non hai niente da vendere", Testo.ROSSO);
            return;
        }
        base.contanti().aggiungi(p.getUniqueId(), totale);
        dillo(p, "venduto tutto per " + Testo.euro(totale) + " in contanti", Testo.VERDE);
        if (ThreadLocalRandom.current().nextDouble() < getConfig().getDouble("probabilita-segnalazione")) {
            Location l = p.getLocation();
            for (Player q : getServer().getOnlinePlayers()) {
                if (!forze(q)) continue;
                q.sendMessage(Testo.msg("segnalato uno scambio sospetto a x " + l.getBlockX() + " z " + l.getBlockZ(), Testo.ROSSO));
                q.playSound(q.getLocation(), Sound.BLOCK_NOTE_BLOCK_PLING, 1f, 0.8f);
            }
        }
    }

    private boolean forze(Player p) {
        return base.fa(p, "carabinieri") || base.fa(p, "polizia") || base.fa(p, "finanza");
    }

    /** Accovacciato + sinistro: sradica (padrone, forze dell'ordine o staff). */
    @EventHandler
    public void onColpo(PrePlayerAttackEntityEvent e) {
        String id = punti.di(e.getAttacked());
        if (id == null) return;
        e.setCancelled(true);
        Player p = e.getPlayer();
        ConfigurationSection s = punti.dati(id);
        if (!p.isSneaking() || !"pianta".equals(s.getString("tipo")) || Stati.legato(p)) return;
        if (!p.getUniqueId().toString().equals(s.getString("padrone")) && !forze(p) && !base.staff(p)) return;
        p.getWorld().playSound(punti.dove(id), Sound.BLOCK_CROP_BREAK, 1f, 0.8f);
        punti.togli(id);
        p.sendActionBar(Testo.t("pianta sradicata", Testo.ORO));
    }
}
