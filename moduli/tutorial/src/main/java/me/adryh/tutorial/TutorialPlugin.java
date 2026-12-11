package me.adryh.tutorial;

import io.papermc.paper.event.player.PrePlayerAttackEntityEvent;
import me.adryh.base.BasePlugin;
import me.adryh.base.Percorso;
import me.adryh.base.Registro;
import me.adryh.base.Testo;
import net.kyori.adventure.bossbar.BossBar;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.title.Title;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.attribute.Attribute;
import org.bukkit.attribute.AttributeInstance;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.block.BlockPlaceEvent;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.entity.EntityDamageEvent;
import org.bukkit.event.entity.FoodLevelChangeEvent;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.player.PlayerAnimationEvent;
import org.bukkit.event.player.PlayerAnimationType;
import org.bukkit.event.player.PlayerCommandPreprocessEvent;
import org.bukkit.event.player.PlayerDropItemEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerItemHeldEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerMoveEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerResourcePackStatusEvent;
import org.bukkit.event.player.PlayerSwapHandItemsEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.ServicePriority;
import org.bukkit.plugin.java.JavaPlugin;

import io.papermc.paper.datacomponent.item.ResolvableProfile;
import net.kyori.adventure.key.Key;
import org.bukkit.entity.Mannequin;
import java.util.function.Consumer;
import java.io.File;
import java.time.Duration;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/** Il percorso di arrivo in aeroporto - @Adryh01 */
public final class TutorialPlugin extends JavaPlugin implements Listener, Percorso {
    private static final String FINITO = "fine";

    private final Map<UUID, Tappa> in = new HashMap<>();
    /** posizione in cui restano mentre parlano, volano o passano lo scanner. */
    private final Set<UUID> fermi = new HashSet<>();
    private final Map<UUID, BossBar> barre = new HashMap<>();
    private final Map<UUID, Long> ultimoMenu = new HashMap<>();
    private final Set<UUID> scansione = new HashSet<>();
    private final Map<UUID, Long> avvisato = new HashMap<>();
    private NamespacedKey chiaveTappa, chiaveFreccia;
    private Dati dati;
    private Testi testi;
    private Scena scena;
    private Volo volo;
    private Dialoghi dialoghi;

    Testi testi() {
        return testi;
    }

    // ------------------------------------------------------------------ per gli altri plugin (citta')

    public boolean parlando(Player p) {
        return dialoghi.parla(p);
    }

    /** Un dialogo gia' scritto (tools/tutorial_pack.py), con la grafica sopra la hotbar. */
    public void dialogo(Player p, String id, Consumer<Boolean> fine) {
        if (!dialoghi.parla(p)) dialoghi.apri(p, testi.pagine(id), fine);
    }

    /** Un dialogo composto al volo: al massimo 3 righe corte, "chi" e' l'id del personaggio. */
    public void dialogo(Player p, String chi, List<String> righe, boolean scelta, Consumer<Boolean> fine) {
        if (dialoghi.parla(p)) return;
        List<String> colori = righe.stream().map(r -> "w".repeat(r.length())).toList();
        dialoghi.apri(p, List.of(new Testi.Pagina(chi, scelta, righe, colori)), fine);
    }

    /** Un NPC con la skin del pacchetto; chi lo crea lo toglie. */
    public Mannequin personaggio(Location l, String npc) {
        return l.getWorld().spawn(l, Mannequin.class, m -> {
            m.setPersistent(false);
            m.setImmovable(true);
            m.setInvulnerable(true);
            m.setGravity(false);
            m.setSilent(true);
            m.setDescription(null);
            m.customName(Component.text(testi.nome(npc), NamedTextColor.WHITE));
            m.setCustomNameVisible(true);
            m.setProfile(ResolvableProfile.resolvableProfile()
                    .skinPatch(skin -> skin.body(Key.key("rp", "entity/npc/" + npc)))
                    .build());
        });
    }

    /** Un banco: l'NPC con la sua scritta sopra la testa (da usare dentro un Punti). */
    public java.util.List<org.bukkit.entity.Entity> banco(Location l, String npc, String titolo, String sotto) {
        Mannequin m = personaggio(l, npc);
        org.bukkit.entity.TextDisplay t = me.adryh.base.Esposti.scritta(l.clone().add(0, 2.35, 0),
                me.adryh.base.Testo.t(titolo, me.adryh.base.Testo.ORO).append(Component.newline())
                        .append(me.adryh.base.Testo.t(sotto, NamedTextColor.WHITE)));
        return java.util.List.of(m, t);
    }

    /** La freccia "dove andare" sopra la hotbar. */
    public void guida(Player p, Location meta, String titolo) {
        p.sendActionBar(indicazione(p, meta, titolo));
    }
    private BasePlugin base;
    private int giri;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        base = BasePlugin.get();
        chiaveTappa = new NamespacedKey(this, "tappa");
        chiaveFreccia = new NamespacedKey(this, "freccia");
        dati = new Dati(new File(getDataFolder(), "tutorial.yml"));
        testi = new Testi(this);
        scena = new Scena(this, dati, testi);
        volo = new Volo(this);
        dialoghi = new Dialoghi(this);
        getServer().getServicesManager().register(Percorso.class, this, this, ServicePriority.Normal);
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getScheduler().runTaskTimer(this, this::giro, 20L, 5L);
        for (Player p : getServer().getOnlinePlayers()) entra(p);
    }

    @Override
    public void onDisable() {
        for (Player p : getServer().getOnlinePlayers()) {
            if (volo != null) volo.ferma(p);
            if (dialoghi != null) dialoghi.chiudi(p);
            sblocca(p);
            togliBarra(p);
        }
        if (scena != null) scena.togli();
    }

    @Override
    public boolean attivo(UUID chi) {
        return in.containsKey(chi);
    }

    // ------------------------------------------------------------------ stato

    private String salvato(Player p) {
        return p.getPersistentDataContainer().get(chiaveTappa, PersistentDataType.STRING);
    }

    private void salva(Player p, String v) {
        if (v == null) p.getPersistentDataContainer().remove(chiaveTappa);
        else p.getPersistentDataContainer().set(chiaveTappa, PersistentDataType.STRING, v);
    }

    private boolean finito(Player p) {
        return FINITO.equals(salvato(p));
    }

    private Registro registro() {
        return getServer().getServicesManager().load(Registro.class);
    }

    private void entra(Player p) {
        sblocca(p);                          // il passo azzerato resta salvato se era uscito a meta'
        if (Volo.finestrino(p.getInventory().getHelmet())) p.getInventory().setHelmet(null);
        if (!dati.attivo() || finito(p) || dati.punto("arrivo") == null) return;
        Tappa t = Tappa.di(salvato(p));
        if (t == null) t = Tappa.VOLO;
        in.put(p.getUniqueId(), t);
        Tappa inizio = t;
        getServer().getScheduler().runTaskLater(this, () -> {
            if (!p.isOnline() || !in.containsKey(p.getUniqueId())) return;
            if (p.getGameMode() == GameMode.SURVIVAL) p.setGameMode(GameMode.ADVENTURE);
            if (inizio == Tappa.VOLO) {
                p.teleport(dati.punto("arrivo"));
                blocca(p);
                aspettaPack(p, 0);
            } else {
                vai(p, inizio);
            }
        }, 10L);
    }

    /** Il volo parte quando il resource pack e' caricato (o dopo mezzo minuto). */
    private void aspettaPack(Player p, int secondi) {
        if (!p.isOnline() || in.get(p.getUniqueId()) != Tappa.VOLO || volo.inVolo(p)) return;
        var stato = p.getResourcePackStatus();
        if (stato == PlayerResourcePackStatusEvent.Status.SUCCESSFULLY_LOADED && secondi >= 2 || secondi >= 30) {
            decolla(p);
        } else {
            getServer().getScheduler().runTaskLater(this, () -> aspettaPack(p, secondi + 1), 20L);
        }
    }

    private void decolla(Player p) {
        blocca(p);
        volo.parti(p, () -> {
            sblocca(p);
            vai(p, Tappa.DOCUMENTI);
        });
    }

    /** Passa alla tappa indicata, saltando quelle gia' fatte. */
    private void vai(Player p, Tappa t) {
        if (!in.containsKey(p.getUniqueId())) return;
        Registro r = registro();
        if (t == Tappa.DOCUMENTI && r.registrato(p.getUniqueId())) t = Tappa.CIBO;
        if (t == Tappa.CIBO && base.preferitiScelti(p)) t = Tappa.DOGANA;
        // una tappa il cui personaggio o macchina non e' stato piazzato si salta
        if (t == Tappa.DOGANA && scena.posizione("dogana") == null) {
            r.consegnaTutto(p);
            t = Tappa.SCANNER;
        }
        if (t == Tappa.SCANNER && dati.punto("scanner") == null) t = Tappa.CARABINIERI;
        if (t == Tappa.CARABINIERI && scena.posizione("carabiniere1") == null && scena.posizione("carabiniere2") == null) t = Tappa.TURISTA;
        if (t == Tappa.TURISTA && scena.posizione("turista") == null) t = Tappa.BUSINESS;
        if (t == Tappa.BUSINESS && scena.posizione("business") == null) t = Tappa.INFORMATORE;
        if (t == Tappa.INFORMATORE && scena.posizione("informatore") == null) t = Tappa.USCITA;
        if (t == Tappa.USCITA && dati.punto("porta") == null) {
            completa(p);
            return;
        }
        in.put(p.getUniqueId(), t);
        salva(p, t.id());
        ultimoMenu.put(p.getUniqueId(), System.currentTimeMillis() - 2500);
        barra(p, t);
        scena.visibilita(p, t, true);
        if (t.ordinal() > Tappa.CIBO.ordinal()) p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 0.7f, 1f);
    }

    private void completa(Player p) {
        in.remove(p.getUniqueId());
        salva(p, FINITO);
        dialoghi.chiudi(p);
        sblocca(p);
        togliBarra(p);
        if (p.getGameMode() == GameMode.ADVENTURE) p.setGameMode(getServer().getDefaultGameMode());
        scena.visibilita(p, null, false);
        p.showTitle(Title.title(Testo.t("benvenuto in citta'", NamedTextColor.WHITE), Testo.t("buona vita a Scirocca", Testo.AZZURRO),
                Title.Times.times(Duration.ofMillis(500), Duration.ofSeconds(4), Duration.ofSeconds(1))));
        p.playSound(p.getLocation(), Sound.UI_TOAST_CHALLENGE_COMPLETE, 0.8f, 1f);
    }

    // ------------------------------------------------------------------ movimento

    /** Fermo sul posto, ma la visuale resta libera (con il passo a zero il campo visivo non cambia). */
    void blocca(Player p) {
        fermi.add(p.getUniqueId());
        p.setWalkSpeed(0f);
        salto(p, 0);
    }

    void sblocca(Player p) {
        fermi.remove(p.getUniqueId());
        p.setWalkSpeed(0.2f);
        salto(p, 0.42);
    }

    private static void salto(Player p, double v) {
        AttributeInstance a = p.getAttribute(Attribute.JUMP_STRENGTH);
        if (a != null) a.setBaseValue(v);
    }

    // ------------------------------------------------------------------ riquadro in alto

    private void barra(Player p, Tappa t) {
        BossBar b = barre.get(p.getUniqueId());
        if (b == null) {
            b = BossBar.bossBar(testi.obiettivo(t), 0f, BossBar.Color.PINK, BossBar.Overlay.PROGRESS);
            barre.put(p.getUniqueId(), b);
            p.showBossBar(b);
        } else {
            b.name(testi.obiettivo(t));
        }
    }

    private void togliBarra(Player p) {
        BossBar b = barre.remove(p.getUniqueId());
        if (b != null) p.hideBossBar(b);
    }

    private Location meta(Tappa t) {
        return switch (t) {
            case DOGANA -> scena.posizione("dogana");
            case SCANNER -> dati.punto("scanner");
            case CARABINIERI -> scena.posizione("carabiniere1") != null ? scena.posizione("carabiniere1") : scena.posizione("carabiniere2");
            case TURISTA -> scena.posizione("turista");
            case BUSINESS -> scena.posizione("business");
            case INFORMATORE -> scena.posizione("informatore");
            case USCITA -> dati.punto("porta");
            default -> null;
        };
    }

    /** "dove andare": freccia rispetto a dove si guarda e distanza. */
    private Component indicazione(Player p, Location a, String titolo) {
        Location da = p.getLocation();
        double angolo = Math.toDegrees(Math.atan2(-(a.getX() - da.getX()), a.getZ() - da.getZ())) - da.getYaw();
        int direzione = Math.floorMod((int) Math.round(angolo / 45), 8);
        return testi.guida(direzione, titolo + "  " + Math.round(da.distance(a)) + " M");
    }

    private void giro() {
        giri++;
        if (giri % 8 == 1) scena.aggiorna();
        if (giri % 2 == 0) scena.anima();
        boolean porta = false;
        Location uscio = dati.punto("porta");
        for (Player p : getServer().getOnlinePlayers()) {
            Tappa t = in.get(p.getUniqueId());
            if (uscio != null && puoUscire(p, t) && uscio.getWorld().equals(p.getWorld())
                    && p.getLocation().distanceSquared(uscio) < 12) {
                porta = true;
            }
            if (giri % 8 == 2) {
                Tappa inMano = bacchettaInMano(p);
                scena.visibilita(p, inMano != null ? inMano : t, false);
            }
            if (dialoghi.parla(p)) {
                dialoghi.rinfresca(p);
                continue;
            }
            if (t == null) continue;
            if (p.getFoodLevel() < 20) p.setFoodLevel(20);
            Location m = meta(t);
            if (m != null && m.getWorld().equals(p.getWorld()) && !scansione.contains(p.getUniqueId())) {
                p.sendActionBar(indicazione(p, m, testi.titolo(t)));
            }
            // le due domande iniziali: se chiude la finestra gliela si riapre
            if (t == Tappa.DOCUMENTI || t == Tappa.CIBO) {
                Registro r = registro();
                if (t == Tappa.DOCUMENTI && r.registrato(p.getUniqueId())) vai(p, Tappa.CIBO);
                else if (t == Tappa.CIBO && base.preferitiScelti(p)) vai(p, Tappa.DOGANA);
                else if (r.aperta(p)) ultimoMenu.put(p.getUniqueId(), System.currentTimeMillis());
                else if (System.currentTimeMillis() - ultimoMenu.getOrDefault(p.getUniqueId(), 0L) > 3000) {
                    ultimoMenu.put(p.getUniqueId(), System.currentTimeMillis());
                    if (t == Tappa.DOCUMENTI) r.apri(p);
                    else base.scegliPreferiti(p);
                }
            }
        }
        scena.porta(porta);
    }

    private boolean puoUscire(Player p, Tappa t) {
        return t == Tappa.USCITA || t == null && (finito(p) || !dati.attivo() || p.hasPermission("scirocca.porta.aeroporto"));
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onMuove(PlayerMoveEvent e) {
        Player p = e.getPlayer();
        Location da = e.getFrom(), a = e.getTo();
        if (da.getX() == a.getX() && da.getZ() == a.getZ() && da.getY() == a.getY()) return;
        UUID id = p.getUniqueId();
        if (fermi.contains(id) && (da.getX() != a.getX() || da.getZ() != a.getZ())) {
            Location fermo = da.clone();
            fermo.setYaw(a.getYaw());
            fermo.setPitch(a.getPitch());
            e.setTo(fermo);
            return;
        }
        Tappa t = in.get(id);
        if (t == Tappa.SCANNER && scena.sottoScanner(a) && scena.scannerLibero() && !scansione.contains(id)) {
            scansione.add(id);
            blocca(p);
            p.sendActionBar(Testo.t("controllo in corso, resta fermo...", Testo.ORO));
            scena.controlla(p, () -> {
                scansione.remove(id);
                if (!p.isOnline()) return;
                sblocca(p);
                p.showTitle(Title.title(Component.empty(), Testo.t("controllo superato", Testo.VERDE)));
                vai(p, Tappa.CARABINIERI);
            });
        }
        porta(e, p, t);
    }

    /** La porta e' un piano: chi guarda verso la citta' (come chi l'ha piazzata) lo passa solo se autorizzato. */
    private void porta(PlayerMoveEvent e, Player p, Tappa t) {
        Location u = dati.punto("porta");
        if (u == null || !u.getWorld().equals(e.getTo().getWorld())) return;
        double rad = Math.toRadians(u.getYaw());
        double nx = -Math.sin(rad), nz = Math.cos(rad);
        double prima = (e.getFrom().getX() - u.getX()) * nx + (e.getFrom().getZ() - u.getZ()) * nz;
        double dopo = (e.getTo().getX() - u.getX()) * nx + (e.getTo().getZ() - u.getZ()) * nz;
        double lato = Math.abs((e.getTo().getX() - u.getX()) * nz - (e.getTo().getZ() - u.getZ()) * nx);
        if (lato > 1.7 || Math.abs(e.getTo().getY() - u.getY()) > 3 || !(prima < 0 && dopo >= 0)) return;
        if (puoUscire(p, t)) {
            if (t == Tappa.USCITA) getServer().getScheduler().runTask(this, () -> completa(p));
        } else {
            e.setCancelled(true);
            if (System.currentTimeMillis() - avvisato.getOrDefault(p.getUniqueId(), 0L) > 2000) {
                avvisato.put(p.getUniqueId(), System.currentTimeMillis());
                p.sendMessage(Testo.msg("la porta si apre solo dopo aver finito tutti i controlli", Testo.ROSSO));
                p.playSound(p.getLocation(), Sound.ENTITY_VILLAGER_NO, 0.8f, 1f);
            }
        }
    }

    // ------------------------------------------------------------------ personaggi

    @EventHandler(priority = EventPriority.LOWEST)
    public void onParla(PlayerInteractEntityEvent e) {
        Player p = e.getPlayer();
        String chi = scena.chi(e.getRightClicked());
        if (chi == null) {
            if (in.containsKey(p.getUniqueId())) e.setCancelled(true);
            return;
        }
        e.setCancelled(true);
        if (e.getHand() != EquipmentSlot.HAND || dialoghi.parla(p) || fermi.contains(p.getUniqueId())) return;
        Location dove = e.getRightClicked().getLocation();
        Location verso = dove.clone().setDirection(p.getLocation().toVector().subtract(dove.toVector()));
        e.getRightClicked().setRotation(verso.getYaw(), 0);
        parla(p, chi);
    }

    private void parla(Player p, String chi) {
        Tappa t = in.get(p.getUniqueId());
        Tappa sua = switch (chi) {
            case "dogana" -> Tappa.DOGANA;
            case "carabiniere1", "carabiniere2" -> Tappa.CARABINIERI;
            case "turista" -> Tappa.TURISTA;
            case "business" -> Tappa.BUSINESS;
            case "informatore" -> Tappa.INFORMATORE;
            default -> null;
        };
        if (t != null && sua != null && sua.ordinal() > t.ordinal()) {
            p.sendMessage(Testo.msg("prima devi finire: " + testi.titolo(t).toLowerCase(), Testo.ORO));
            return;
        }
        if (t == Tappa.USCITA && chi.equals("informatore")) chi = "fine";
        if (sua == null && !chi.equals("fine")) {               // comparse
            dialoghi.apri(p, testi.pagine(chi), si -> {});
            return;
        }
        String voce = chi.startsWith("carabiniere") ? "carabiniere1" : chi;
        if (voce.equals("dogana") && t != Tappa.DOGANA) {      // chi ha gia' i documenti non risponde di nuovo
            List<Testi.Pagina> senzaScelta = new ArrayList<>(testi.pagine(voce));
            senzaScelta.removeIf(Testi.Pagina::scelta);
            dialoghi.apri(p, senzaScelta, si -> {});
            return;
        }
        Tappa adesso = t;
        dialoghi.apri(p, testi.pagine(voce), si -> {
            if (adesso != sua || sua == null) return;
            if (sua == Tappa.DOGANA) consegna(p, si);
            else vai(p, Tappa.values()[sua.ordinal() + 1]);
        });
    }

    private void consegna(Player p, boolean si) {
        if (!si) {
            dialoghi.apri(p, testi.pagine("dogana_no"), ancora -> consegna(p, ancora));
            return;
        }
        registro().consegnaTutto(p);
        p.showTitle(Title.title(Component.empty(), Testo.t("documenti ricevuti", Testo.VERDE)));
        p.playSound(p.getLocation(), Sound.ENTITY_PLAYER_LEVELUP, 0.8f, 1.4f);
        vai(p, Tappa.SCANNER);
    }

    @EventHandler
    public void onBraccio(PlayerAnimationEvent e) {
        if (e.getAnimationType() == PlayerAnimationType.ARM_SWING && dialoghi.parla(e.getPlayer())) dialoghi.clic(e.getPlayer());
    }

    @EventHandler
    public void onRotella(PlayerItemHeldEvent e) {
        if (dialoghi.parla(e.getPlayer()) && e.getPreviousSlot() != e.getNewSlot()) {
            e.setCancelled(true);
            dialoghi.rotella(e.getPlayer());
        }
    }

    // ------------------------------------------------------------------ durante il percorso non si fa altro

    @EventHandler(priority = EventPriority.LOWEST)
    public void onDanno(EntityDamageEvent e) {
        if (e.getEntity() instanceof Player p && in.containsKey(p.getUniqueId())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onPicchia(EntityDamageByEntityEvent e) {
        if (e.getDamager() instanceof Player p && in.containsKey(p.getUniqueId())) e.setCancelled(true);
    }

    @EventHandler
    public void onAttacca(PrePlayerAttackEntityEvent e) {
        if (scena.chi(e.getAttacked()) != null) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onFame(FoodLevelChangeEvent e) {
        if (in.containsKey(e.getEntity().getUniqueId())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onRompe(BlockBreakEvent e) {
        if (in.containsKey(e.getPlayer().getUniqueId())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onPiazza(BlockPlaceEvent e) {
        if (in.containsKey(e.getPlayer().getUniqueId())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onButta(PlayerDropItemEvent e) {
        if (in.containsKey(e.getPlayer().getUniqueId())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onScambiaMani(PlayerSwapHandItemsEvent e) {
        if (in.containsKey(e.getPlayer().getUniqueId())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onInventario(InventoryClickEvent e) {
        if (Volo.finestrino(e.getCurrentItem()) || volo.inVolo((Player) e.getWhoClicked())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onComando(PlayerCommandPreprocessEvent e) {
        Player p = e.getPlayer();
        if (!in.containsKey(p.getUniqueId()) || p.hasPermission("scirocca.admin")) return;
        e.setCancelled(true);
        p.sendMessage(Testo.msg("prima finisci il percorso di arrivo", Testo.ROSSO));
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        entra(e.getPlayer());
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onEsce(PlayerQuitEvent e) {
        Player p = e.getPlayer();
        volo.ferma(p);
        dialoghi.chiudi(p);
        sblocca(p);
        togliBarra(p);
        scansione.remove(p.getUniqueId());
        in.remove(p.getUniqueId());
        ultimoMenu.remove(p.getUniqueId());
        avvisato.remove(p.getUniqueId());
    }

    // ------------------------------------------------------------------ preparazione (staff)

    private ItemStack bacchetta(Tappa t) {
        ItemStack item = new ItemStack(Material.STICK);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", "freccia"));
        m.displayName(Testo.t("frecce verso: " + t.id(), Testo.VERDE));
        m.lore(List.of(Testo.t("destro su un blocco: la freccia si attacca sopra", Testo.GRIGIO),
                Testo.t("sinistro su quel blocco: la togli", Testo.GRIGIO),
                Testo.t("la freccia punta dove stai guardando", Testo.GRIGIO)));
        m.getPersistentDataContainer().set(chiaveFreccia, PersistentDataType.STRING, t.id());
        item.setItemMeta(m);
        return item;
    }

    private Tappa bacchettaInMano(Player p) {
        ItemStack item = p.getInventory().getItemInMainHand();
        if (item.getType() != Material.STICK || !item.hasItemMeta()) return null;
        return Tappa.di(item.getItemMeta().getPersistentDataContainer().get(chiaveFreccia, PersistentDataType.STRING));
    }

    @EventHandler(priority = EventPriority.LOW)
    public void onBacchetta(PlayerInteractEvent e) {
        Player p = e.getPlayer();
        ItemStack item = e.getItem();
        if (e.getHand() != EquipmentSlot.HAND || item == null || !item.hasItemMeta()) return;
        Tappa t = Tappa.di(item.getItemMeta().getPersistentDataContainer().get(chiaveFreccia, PersistentDataType.STRING));
        if (t == null || !p.hasPermission("scirocca.admin")) return;
        e.setCancelled(true);
        var blocco = e.getClickedBlock();
        if (blocco == null || e.getAction() == Action.PHYSICAL) return;
        // la freccia sta al centro della faccia superiore del blocco, girata sui quattro lati
        Location l = blocco.getLocation().add(0.5, blocco.getBoundingBox().getHeight() > 0
                ? blocco.getBoundingBox().getMaxY() - blocco.getY() : 1, 0.5);
        l.setYaw(Math.floorMod(Math.round(p.getLocation().getYaw() / 90f), 4) * 90f);
        List<Location> elenco = dati.frecce(t);
        boolean cera = elenco.removeIf(x -> x.getWorld().equals(l.getWorld()) && x.getBlockX() == l.getBlockX()
                && x.getBlockZ() == l.getBlockZ() && Math.abs(x.getY() - l.getY()) < 0.6);
        if (e.getAction() == Action.RIGHT_CLICK_BLOCK) elenco.add(l);      // destro: mette (o rigira)
        else if (!cera) return;
        p.playSound(l, e.getAction() == Action.RIGHT_CLICK_BLOCK ? Sound.BLOCK_STONE_PLACE : Sound.BLOCK_STONE_BREAK, 1f, 1.2f);
        dati.frecce(t, elenco);
        scena.togli();
        scena.aggiorna();
        scena.visibilita(p, t, false);       // chi le piazza le vede subito
        p.sendActionBar(Testo.t("frecce " + t.id() + ": " + elenco.size(), Testo.VERDE));
    }

    private static Location qui(Player p) {
        Location l = p.getLocation().clone();
        l.setX(Math.round(l.getX() * 2) / 2.0);          // al centro o a meta' blocco
        l.setZ(Math.round(l.getZ() * 2) / 2.0);
        l.setYaw(Math.round(l.getYaw() / 45f) * 45f);
        l.setPitch(0);
        return l;
    }

    private List<String> mancanti() {
        List<String> out = new ArrayList<>();
        if (dati.punto("arrivo") == null) out.add("arrivo");
        for (String n : List.of("dogana", "carabiniere1", "carabiniere2", "turista", "business", "informatore")) {
            if (scena.posizione(n) == null) out.add("npc " + n);
        }
        if (dati.punto("scanner") == null) out.add("scanner");
        if (dati.punto("porta") == null) out.add("porta");
        for (Tappa t : Tappa.values()) {
            if (t.ordinal() >= Tappa.DOGANA.ordinal() && dati.frecce(t).isEmpty()) out.add("frecce " + t.id());
        }
        return out;
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        String che = a.length > 0 ? a[0].toLowerCase() : "";
        if ((che.equals("reset") || che.equals("salta")) && a.length == 2) {
            Player t = getServer().getPlayerExact(a[1]);
            if (t == null) {
                s.sendMessage(Testo.msg("giocatore non online", Testo.ROSSO));
            } else if (che.equals("salta")) {
                volo.ferma(t);
                registro().consegnaTutto(t);
                if (in.containsKey(t.getUniqueId())) completa(t);
                else salva(t, FINITO);
                s.sendMessage(Testo.msg(t.getName() + " ha saltato il percorso", Testo.VERDE));
            } else {
                salva(t, null);
                volo.ferma(t);
                dialoghi.chiudi(t);
                togliBarra(t);
                in.remove(t.getUniqueId());
                entra(t);
                s.sendMessage(Testo.msg(t.getName() + " ricomincia dall'aereo", Testo.VERDE));
            }
            return true;
        }
        if (!(s instanceof Player p)) return true;
        switch (che) {
            case "arrivo", "scanner", "porta" -> {
                Location l = qui(p);
                if (!che.equals("arrivo")) l.setY(Math.round(l.getY() * 2) / 2.0);
                dati.punto(che, l);
                scena.togli();
                scena.aggiorna();
                p.sendMessage(Testo.msg(che + " messo qui" + (che.equals("porta") ? ": guardavi verso la citta'" : ""), Testo.VERDE));
            }
            case "npc", "rimuovi" -> {
                if (a.length != 2 || !testi.personaggio(a[1].toLowerCase())) {
                    p.sendMessage(Testo.msg("personaggi: " + String.join(", ", testi.personaggi()), Testo.GRIGIO));
                    return true;
                }
                String n = a[1].toLowerCase();
                dati.punto("npc." + n, che.equals("npc") ? qui(p) : null);
                scena.togli();
                scena.aggiorna();
                p.sendMessage(Testo.msg(testi.nome(n) + (che.equals("npc") ? " messo qui" : " rimosso"), Testo.VERDE));
            }
            case "frecce" -> {
                Tappa t = a.length == 2 ? Tappa.di(a[1]) : null;
                if (t == null || t.ordinal() < Tappa.DOGANA.ordinal()) {
                    p.sendMessage(Testo.msg("/tutorial frecce <dogana|scanner|carabinieri|turista|business|informatore|uscita>", Testo.GRIGIO));
                    return true;
                }
                p.getInventory().addItem(bacchetta(t));
                p.sendMessage(Testo.msg("destro sul pavimento per mettere le frecce verso: " + t.id(), Testo.VERDE));
            }
            case "attiva" -> {
                if (dati.punto("arrivo") == null) {
                    p.sendMessage(Testo.msg("prima metti il punto di arrivo: /tutorial arrivo", Testo.ROSSO));
                    return true;
                }
                dati.attivo(true);
                List<String> m = mancanti();
                p.sendMessage(Testo.msg("percorso attivo per chi entra (per provarlo: /tutorial reset " + p.getName() + ")", Testo.VERDE));
                if (!m.isEmpty()) p.sendMessage(Testo.msg("tappe che verranno saltate, mancano: " + String.join(", ", m), Testo.ORO));
            }
            case "disattiva" -> {
                dati.attivo(false);
                for (Player x : getServer().getOnlinePlayers()) {
                    if (!in.containsKey(x.getUniqueId())) continue;
                    volo.ferma(x);
                    dialoghi.chiudi(x);
                    sblocca(x);
                    togliBarra(x);
                    in.remove(x.getUniqueId());
                }
                p.sendMessage(Testo.msg("percorso spento", Testo.VERDE));
            }
            case "stato" -> {
                List<String> m = mancanti();
                p.sendMessage(Testo.msg("percorso " + (dati.attivo() ? "attivo" : "spento")
                        + (m.isEmpty() ? ", c'e' tutto" : ", mancano: " + String.join(", ", m)), Testo.AZZURRO));
            }
            default -> p.sendMessage(Testo.msg("/tutorial arrivo | npc <nome> | rimuovi <nome> | frecce <tappa> | scanner | porta"
                    + " | stato | attiva | disattiva | reset <player> | salta <player>", Testo.GRIGIO));
        }
        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        if (a.length == 1) {
            return filtra(List.of("arrivo", "npc", "rimuovi", "frecce", "scanner", "porta", "stato", "attiva", "disattiva", "reset", "salta"), a[0]);
        }
        if (a.length == 2 && (a[0].equalsIgnoreCase("npc") || a[0].equalsIgnoreCase("rimuovi"))) return filtra(testi.personaggi(), a[1]);
        if (a.length == 2 && a[0].equalsIgnoreCase("frecce")) {
            return filtra(java.util.Arrays.stream(Tappa.values()).filter(t -> t.ordinal() >= Tappa.DOGANA.ordinal()).map(Tappa::id).toList(), a[1]);
        }
        return null;
    }

    private static List<String> filtra(List<String> tutti, String inizio) {
        return tutti.stream().filter(x -> x.startsWith(inizio.toLowerCase())).toList();
    }
}
