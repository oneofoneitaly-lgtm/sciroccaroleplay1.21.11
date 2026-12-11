package me.adryh.citta;

import me.adryh.base.BasePlugin;
import me.adryh.base.Occupazioni;
import me.adryh.base.Testo;
import me.adryh.tutorial.TutorialPlugin;
import me.adryh.veicoli.VeicoliPlugin;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.block.Block;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Display;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Interaction;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.entity.TextDisplay;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerInteractEntityEvent;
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
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** La citta': punti piazzati dallo staff (NPC, ologrammi, oggetti) e i servizi collegati - @Adryh01 */
public final class CittaPlugin extends JavaPlugin implements Listener {
    private static final Map<String, String> NPC = Map.of(
            "noleggio", "noleggiatore", "minatore", "minatore", "boscaiolo", "boscaiolo",
            "telefoni", "telefonista", "leroymerlin", "commesso", "cracco", "chef");
    private static final List<String> TIPI = List.of("noleggio", "minatore", "boscaiolo", "telefoni", "leroymerlin",
            "cracco", "ascia", "piccone", "cestino", "distributore");
    private static final List<String> DESTINAZIONI = List.of("ospedale", "polizia", "ristorante", "telefoni", "mercato", "banca",
            "miniera", "boscaiolo", "lavoro", "noleggio");

    BasePlugin base;
    TutorialPlugin tutorial;
    VeicoliPlugin veicoli;
    private NamespacedKey chiavePunto;
    private File archivio;
    private YamlConfiguration punti;
    private final Map<String, List<Entity>> vive = new HashMap<>();

    private Noleggio noleggio;
    private Raccolta raccolta;
    private Negozi negozi;
    Mappa mappa;
    Gps gps;
    Quest quest;
    Telefono telefono;
    private Cestino cestino;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        base = BasePlugin.get();
        tutorial = JavaPlugin.getPlugin(TutorialPlugin.class);
        veicoli = JavaPlugin.getPlugin(VeicoliPlugin.class);
        chiavePunto = new NamespacedKey(this, "punto");
        archivio = new File(getDataFolder(), "citta.yml");
        punti = YamlConfiguration.loadConfiguration(archivio);

        noleggio = new Noleggio(this);
        raccolta = new Raccolta(this);
        negozi = new Negozi(this);
        gps = new Gps(this);
        mappa = new Mappa(this);
        telefono = new Telefono(this);
        cestino = new Cestino(this);
        quest = new Quest(this, noleggio);
        getServer().getPluginManager().registerEvents(quest, this);
        getServer().getPluginManager().registerEvents(gps, this);
        getCommand("quest").setExecutor(quest);
        for (Listener l : new Listener[]{this, raccolta, mappa, telefono, cestino, new Rapina(this)}) {
            getServer().getPluginManager().registerEvents(l, this);
        }
        getServer().getScheduler().runTaskTimer(this, this::aggiorna, 20L, 40L);
    }

    @Override
    public void onDisable() {
        vive.values().forEach(l -> l.forEach(Entity::remove));
        vive.clear();
        if (gps != null) gps.spegni();
        if (quest != null) quest.spegni();
        if (raccolta != null) raccolta.ripristinaTutto();
    }

    // ------------------------------------------------------------------ utilita'

    boolean soldi(Player p, double prezzo) {
        if (base.banca().preleva(p.getUniqueId(), prezzo)) return true;
        p.sendMessage(Testo.msg("non hai abbastanza soldi in banca: servono " + Testo.euro(prezzo), Testo.ROSSO));
        p.playSound(p.getLocation(), org.bukkit.Sound.ENTITY_VILLAGER_NO, 1f, 1f);
        return false;
    }

    void dai(Player p, ItemStack item) {
        p.getInventory().addItem(item).values().forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
    }

    /** Avvisa chi e' in servizio nei lavori indicati. */
    List<Player> inServizio(String... lavori) {
        Occupazioni o = getServer().getServicesManager().load(Occupazioni.class);
        if (o == null) return List.of();
        List<String> voluti = List.of(lavori);
        List<Player> out = new ArrayList<>();
        for (Player p : getServer().getOnlinePlayers()) {
            if (voluti.contains(o.lavoro(p.getUniqueId())) && o.inServizio(p.getUniqueId())) out.add(p);
        }
        return out;
    }

    // ------------------------------------------------------------------ punti

    private Location posizione(ConfigurationSection c) {
        var mondo = getServer().getWorld(c.getString("mondo", ""));
        if (mondo == null) return null;
        return new Location(mondo, c.getDouble("x"), c.getDouble("y"), c.getDouble("z"), (float) c.getDouble("yaw"), 0);
    }

    private void salva() {
        try {
            punti.save(archivio);
        } catch (IOException e) {
            getLogger().warning("Salvataggio punti fallito: " + e.getMessage());
        }
    }

    private void aggiorna() {
        ConfigurationSection tutti = punti.getConfigurationSection("punti");
        if (tutti == null) return;
        for (String id : tutti.getKeys(false)) {
            List<Entity> e = vive.get(id);
            if (e != null && e.stream().allMatch(Entity::isValid)) continue;
            ConfigurationSection c = tutti.getConfigurationSection(id);
            Location l = posizione(c);
            if (l == null || !l.getWorld().isChunkLoaded(l.getBlockX() >> 4, l.getBlockZ() >> 4)) continue;
            if (e != null) e.forEach(Entity::remove);
            vive.put(id, crea(id, c.getString("tipo"), l));
        }
    }

    private Entity segna(Entity e, String id) {
        e.getPersistentDataContainer().set(chiavePunto, PersistentDataType.STRING, id);
        e.setPersistent(false);
        return e;
    }

    private TextDisplay scritta(Location l, Component testo) {
        return l.getWorld().spawn(l, TextDisplay.class, t -> {
            t.text(testo);
            t.setBillboard(Display.Billboard.CENTER);
            t.setPersistent(false);
        });
    }

    private Interaction zona(Location l, float largo, float alto) {
        return l.getWorld().spawn(l, Interaction.class, i -> {
            i.setInteractionWidth(largo);
            i.setInteractionHeight(alto);
            i.setResponsive(true);
        });
    }

    private ItemDisplay oggetto(Location l, ItemStack item, float scala) {
        return l.getWorld().spawn(l, ItemDisplay.class, d -> {
            d.setItemStack(item);
            d.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(scala, scala, scala), new Quaternionf()));
        });
    }

    private static Component due(String titolo, net.kyori.adventure.text.format.TextColor colore, String... righe) {
        Component c = Testo.t(titolo, colore);
        for (String r : righe) c = c.append(Component.newline()).append(Testo.t(r, NamedTextColor.WHITE));
        return c;
    }

    private List<Entity> crea(String id, String tipo, Location l) {
        List<Entity> out = new ArrayList<>();
        String npc = NPC.get(tipo);
        if (npc != null) {
            out.add(segna(tutorial.personaggio(l, npc), id));
            Component t = switch (tipo) {
                case "noleggio" -> due("NOLEGGIO SCOOTER", Testo.AZZURRO,
                        "1 ora - " + Testo.euro(getConfig().getDouble("noleggio.prezzo")), "parla con l'addetto");
                case "minatore" -> due("MINATORE", Testo.ORO, "vendi qui i minerali");
                case "boscaiolo" -> due("BOSCAIOLO", Testo.VERDE, "vendi qui la legna");
                case "telefoni" -> due("NEGOZIO ILIAD", Testo.ROSSO, "telefoni e SIM");
                case "leroymerlin" -> due("LEROY MERLIN", Testo.VERDE, "materiali e fai da te");
                default -> due("RISTORANTE DA CRACCO", Testo.ORO, "alta cucina");
            };
            out.add(segna(scritta(l.clone().add(0, 2.35, 0), t), id));
            return out;
        }
        if (tipo.equals("ascia") || tipo.equals("piccone")) {
            Location su = l.clone().add(0, 1.25, 0);
            out.add(segna(oggetto(su, new ItemStack(tipo.equals("ascia") ? Material.IRON_AXE : Material.IRON_PICKAXE), 1.1f), id));
            out.add(segna(scritta(l.clone().add(0, 0.2, 0), due(tipo.toUpperCase(), Testo.ORO,
                    Testo.euro(getConfig().getDouble("attrezzi." + tipo)), "click per comprare")), id));
            out.add(segna(zona(l.clone(), 0.9f, 1.8f), id));
            return out;
        }
        int alto = tipo.equals("distributore") ? 32 : 22;
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("veicoli", "c_" + tipo));
        item.setItemMeta(m);
        out.add(segna(oggetto(l.clone().add(0, alto / 32.0, 0), item, 2f), id));
        out.add(segna(zona(l.clone(), tipo.equals("distributore") ? 1.6f : 1.1f, alto / 16f), id));
        return out;
    }

    private void piazza(Player p, String tipo) {
        Location l = p.getLocation();
        // al centro del blocco, rivolto verso chi lo piazza
        float yaw = Math.floorMod(Math.round((l.getYaw() + 180f) / 90f), 4) * 90f;
        String id = UUID.randomUUID().toString().substring(0, 8);
        String k = "punti." + id + ".";
        punti.set(k + "tipo", tipo);
        punti.set(k + "mondo", l.getWorld().getName());
        punti.set(k + "x", l.getBlockX() + 0.5);
        punti.set(k + "y", l.getY());
        punti.set(k + "z", l.getBlockZ() + 0.5);
        punti.set(k + "yaw", yaw);
        salva();
        if (tipo.equals("cestino") || tipo.equals("distributore")) blocchi(l, tipo, Material.BARRIER, Material.AIR);
        aggiorna();
    }

    private static void blocchi(Location l, String tipo, Material nuovo, Material vecchio) {
        Block b = l.getBlock();
        for (int i = 0; i < (tipo.equals("distributore") ? 2 : 1); i++, b = b.getRelative(0, 1, 0)) {
            if (b.getType() == vecchio) b.setType(nuovo, false);
        }
    }

    private void rimuovi(Player p) {
        ConfigurationSection tutti = punti.getConfigurationSection("punti");
        String vicino = null;
        double meglio = 3.5 * 3.5;
        if (tutti != null) {
            for (String id : tutti.getKeys(false)) {
                Location l = posizione(tutti.getConfigurationSection(id));
                if (l == null || !l.getWorld().equals(p.getWorld()) || l.distanceSquared(p.getLocation()) >= meglio) continue;
                meglio = l.distanceSquared(p.getLocation());
                vicino = id;
            }
        }
        if (vicino == null) {
            p.sendMessage(Testo.msg("nessun punto entro 3 blocchi", Testo.ROSSO));
            return;
        }
        ConfigurationSection c = tutti.getConfigurationSection(vicino);
        String tipo = c.getString("tipo");
        if (tipo.equals("cestino") || tipo.equals("distributore")) blocchi(posizione(c), tipo, Material.AIR, Material.BARRIER);
        punti.set("punti." + vicino, null);
        salva();
        List<Entity> e = vive.remove(vicino);
        if (e != null) e.forEach(Entity::remove);
        p.sendMessage(Testo.msg("rimosso: " + tipo, Testo.VERDE));
    }

    /** Dove porta il GPS: la destinazione messa con /citta destinazione, oppure il primo punto di quel tipo. */
    Location destinazione(String nome) {
        ConfigurationSection d = punti.getConfigurationSection("destinazioni." + nome);
        if (d != null) return posizione(d);
        String tipo = switch (nome) {
            case "ristorante" -> "cracco";
            case "mercato" -> "leroymerlin";
            default -> nome;
        };
        ConfigurationSection tutti = punti.getConfigurationSection("punti");
        if (tutti != null) {
            for (String id : tutti.getKeys(false)) {
                if (tipo.equals(tutti.getString(id + ".tipo"))) return posizione(tutti.getConfigurationSection(id));
            }
        }
        return null;
    }

    // ------------------------------------------------------------------ click

    @EventHandler
    public void onClick(PlayerInteractEntityEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        String id = e.getRightClicked().getPersistentDataContainer().get(chiavePunto, PersistentDataType.STRING);
        if (id == null) return;
        e.setCancelled(true);
        Player p = e.getPlayer();
        if (e.getHand() != EquipmentSlot.HAND || tutorial.parlando(p)) return;
        String tipo = punti.getString("punti." + id + ".tipo", "");
        switch (tipo) {
            case "noleggio" -> noleggio.parla(p);
            case "minatore", "boscaiolo" -> raccolta.vendi(p, tipo);
            case "telefoni" -> tutorial.dialogo(p, "telefonista", si -> {
                if (si) negozi.telefoni(p);
            });
            case "leroymerlin" -> tutorial.dialogo(p, "commesso", si -> negozi.apri(p, "leroymerlin", "leroy merlin"));
            case "cracco" -> tutorial.dialogo(p, "chef", si -> negozi.apri(p, "cracco", "da cracco"));
            case "ascia", "piccone" -> negozi.attrezzo(p, tipo);
            case "cestino" -> cestino.apri(p);
            case "distributore" -> negozi.distributore(p);
            default -> {
            }
        }
    }

    // ------------------------------------------------------------------ comandi

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        if (cmd.getName().equals("gps")) {
            mappa.ferma(p);
            return true;
        }
        String sub = a.length > 0 ? a[0].toLowerCase() : "";
        if (sub.equals("piazza") && a.length == 2 && TIPI.contains(a[1].toLowerCase())) {
            piazza(p, a[1].toLowerCase());
            p.sendMessage(Testo.msg("piazzato: " + a[1].toLowerCase(), Testo.VERDE));
        } else if (sub.equals("rimuovi")) {
            rimuovi(p);
        } else if (sub.equals("destinazione") && a.length == 2 && DESTINAZIONI.contains(a[1].toLowerCase())) {
            Location l = p.getLocation();
            String k = "destinazioni." + a[1].toLowerCase() + ".";
            punti.set(k + "mondo", l.getWorld().getName());
            punti.set(k + "x", l.getX());
            punti.set(k + "y", l.getY());
            punti.set(k + "z", l.getZ());
            salva();
            p.sendMessage(Testo.msg("destinazione gps salvata: " + a[1].toLowerCase(), Testo.VERDE));
        } else if (sub.equals("mappa")) {
            Player t = a.length > 1 ? getServer().getPlayerExact(a[1]) : p;
            if (t != null) mappa.dai(t);
        } else {
            p.sendMessage(Testo.msg("/citta piazza <" + String.join("|", TIPI) + ">", Testo.GRIGIO));
            p.sendMessage(Testo.msg("/citta rimuovi | destinazione <" + String.join("|", DESTINAZIONI) + "> | mappa [nome]", Testo.GRIGIO));
        }
        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> out = new ArrayList<>();
        if (a.length == 1) out.addAll(List.of("piazza", "rimuovi", "destinazione", "mappa"));
        else if (a.length == 2 && a[0].equalsIgnoreCase("piazza")) out.addAll(TIPI);
        else if (a.length == 2 && a[0].equalsIgnoreCase("destinazione")) out.addAll(DESTINAZIONI);
        else return null;
        out.removeIf(x -> !x.startsWith(a[a.length - 1].toLowerCase()));
        return out;
    }
}
