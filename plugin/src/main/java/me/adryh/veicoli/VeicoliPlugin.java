package me.adryh.veicoli;

import io.papermc.paper.event.player.PrePlayerAttackEntityEvent;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.OfflinePlayer;
import org.bukkit.Location;
import org.bukkit.NamespacedKey;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.EntityDamageEvent;
import org.bukkit.event.entity.EntityDismountEvent;
import org.bukkit.event.player.PlayerArmorStandManipulateEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Random;
import java.util.Set;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Veicoli guidabili con WASD - @Adryh01 */
public final class VeicoliPlugin extends JavaPlugin implements Listener {
    NamespacedKey chiaveVeicolo;
    private final Map<String, Tipo> tipi = new LinkedHashMap<>();
    private final Map<UUID, Veicolo> veicoli = new LinkedHashMap<>();
    private File archivio;
    private int ticks;
    private Hud hud;
    private final YamlConfiguration persi = new YamlConfiguration();
    private final Random caso = new SecureRandom();

    @Override
    public void onEnable() {
        saveDefaultConfig();
        chiaveVeicolo = new NamespacedKey(this, "veicolo");
        hud = new Hud(this);
        getServer().getPluginManager().registerEvents(hud, this);
        caricaTipi();
        archivio = new File(getDataFolder(), "parcheggiati.yml");
        carica();
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getScheduler().runTaskTimer(this, this::tick, 1L, 1L);
        getLogger().info(tipi.size() + " modelli, " + veicoli.size() + " veicoli immatricolati.");
    }

    @Override
    public void onDisable() {
        salva();
        veicoli.values().forEach(Veicolo::despawn);
    }

    private void tick() {
        ticks++;
        for (Veicolo v : veicoli.values()) {
            if (!v.fuori) continue;
            if (ticks % 20 == 0) {
                if (!v.chunkCaricato()) v.despawn();
                else if (!v.spawnato()) v.spawn();
                else if (v.guidatore() == null) v.creaCliccabile();
            }
            v.tick();
        }
        if (ticks % 6000 == 0) salva();
    }

    /** Le forze dell'ordine usano sempre i nostri modelli. */
    private static final Set<String> FORZE = Set.of("polizia", "carabinieri", "finanza", "militari");

    private void caricaTipi() {
        boolean extra = extraAttivi();
        // coi veicoli extra, i nostri civili restano da parte (config: veicoli-originali: true per riaverli)
        boolean originali = !extra || getConfig().getBoolean("veicoli-originali", false);
        caricaTipi("veicoli.yml", originali);
        if (extra) caricaTipi("extra.yml", true);
    }

    private void caricaTipi(String file, boolean tutti) {
        YamlConfiguration y = YamlConfiguration.loadConfiguration(
                new InputStreamReader(getResource(file), StandardCharsets.UTF_8));
        ConfigurationSection s = y.getConfigurationSection("veicoli");
        for (String id : s.getKeys(false)) {
            ConfigurationSection c = s.getConfigurationSection(id);
            if (!tutti && !FORZE.contains(c.getString("categoria")) && !"noleggio".equals(c.getString("categoria"))) continue;
            tipi.put(id, Tipo.load(id, c, getConfig().getConfigurationSection("prestazioni." + id)));
        }
    }

    /** veicoli-extra: auto = solo se c'e' il link del pacchetto extra; si / no per forzare. */
    private boolean extraAttivi() {
        String scelta = getConfig().getString("veicoli-extra", "auto").toLowerCase();
        if (scelta.equals("si") || scelta.equals("true")) return true;
        if (scelta.equals("no") || scelta.equals("false")) return false;
        return !getConfig().getString("resource-pack-extra.url", "").isBlank();
    }

    // ------------------------------------------------------------------ salvataggio

    private void carica() {
        if (!archivio.exists()) return;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(archivio);
        for (String k : y.getKeys(false)) {
            ConfigurationSection c = y.getConfigurationSection(k);
            Tipo t = tipi.get(c.getString("tipo"));
            if (t == null) {
                persi.set(k, c);          // modello sparito: la scheda non si butta via
                continue;
            }
            UUID id = UUID.fromString(k);
            Veicolo v = new Veicolo(this, id, t, UUID.fromString(c.getString("proprietario")),
                    c.getString("mondo", ""), c.getDouble("x"), c.getDouble("y"), c.getDouble("z"),
                    (float) c.getDouble("yaw"));
            v.colore = c.getString("colore");
            v.salute = c.getDouble("salute", 100);
            v.benzina = c.getDouble("benzina", 100);
            v.freni = c.getDouble("freni", 100);
            v.gomme = c.getDouble("gomme", 100);
            v.batteria = c.getDouble("batteria", 100);
            v.stage(c.getInt("stage"));
            v.targa = c.getString("targa", "");
            v.telaio = c.getString("telaio", "");
            v.venditore = c.getString("venditore", "");
            v.servizio = c.getString("servizio", "");
            v.prezzo = c.getDouble("prezzo");
            v.immatricolato = c.getLong("immatricolato", System.currentTimeMillis());
            v.fuori = c.getBoolean("fuori", true);        // i salvataggi vecchi avevano solo mezzi nel mondo
            if (v.targa.isEmpty()) v.targa = nuovaTarga("");
            if (v.telaio.isEmpty()) v.telaio = nuovoTelaio();
            veicoli.put(id, v);
        }
    }

    public void salva() {
        YamlConfiguration y = new YamlConfiguration();
        for (String k : persi.getKeys(false)) y.set(k, persi.get(k));
        for (Veicolo v : veicoli.values()) {
            if (v.esposto) continue;
            String k = v.id + ".";
            y.set(k + "tipo", v.tipo.id());
            y.set(k + "proprietario", v.proprietario.toString());
            y.set(k + "stage", v.stage);
            y.set(k + "targa", v.targa);
            y.set(k + "telaio", v.telaio);
            y.set(k + "venditore", v.venditore);
            y.set(k + "servizio", v.servizio);
            y.set(k + "prezzo", v.prezzo);
            y.set(k + "immatricolato", v.immatricolato);
            y.set(k + "fuori", v.fuori);
            y.set(k + "mondo", v.mondo);
            y.set(k + "x", v.x);
            y.set(k + "y", v.y);
            y.set(k + "z", v.z);
            y.set(k + "yaw", v.fisica.yaw);
            y.set(k + "colore", v.colore);
            y.set(k + "salute", v.salute);
            y.set(k + "benzina", v.benzina);
            y.set(k + "freni", v.freni);
            y.set(k + "gomme", v.gomme);
            y.set(k + "batteria", v.batteria);
        }
        try {
            y.save(archivio);
        } catch (IOException e) {
            getLogger().warning("Salvataggio veicoli fallito: " + e.getMessage());
        }
    }

    // ------------------------------------------------------------------ registro (API per gli altri plugin)

    public Collection<Tipo> tipi() {
        return tipi.values();
    }

    public Tipo tipo(String id) {
        return tipi.get(id);
    }

    /** Tutti i veicoli di un giocatore, in garage e non. */
    public List<Veicolo> di(UUID proprietario) {
        return veicoli.values().stream().filter(v -> v.proprietario.equals(proprietario)).toList();
    }

    public Veicolo veicolo(UUID id) {
        return veicoli.get(id);
    }

    public Veicolo perTarga(String targa) {
        String cercata = targa.replace(" ", "");
        return veicoli.values().stream().filter(v -> v.targa.replace(" ", "").equalsIgnoreCase(cercata))
                .findFirst().orElse(null);
    }

    /** Il veicolo nel mondo piu' vicino entro il raggio. */
    public Veicolo piuVicino(Player p, double raggio) {
        Veicolo vicino = null;
        double best = raggio * raggio;
        for (Veicolo v : veicoli.values()) {
            if (v.esposto || !v.fuori || !v.mondo.equals(p.getWorld().getName())) continue;
            double dx = v.x - p.getLocation().getX(), dz = v.z - p.getLocation().getZ();
            if (dx * dx + dz * dz < best) {
                best = dx * dx + dz * dz;
                vicino = v;
            }
        }
        return vicino;
    }

    public boolean vicino(Player p, Veicolo v, double raggio) {
        if (!v.fuori || !v.mondo.equals(p.getWorld().getName())) return false;
        double dx = v.x - p.getLocation().getX(), dz = v.z - p.getLocation().getZ();
        return dx * dx + dz * dz <= raggio * raggio;
    }

    /** Il veicolo a cui appartiene un'entita' (o su cui si e' seduti), null se non e' un veicolo. */
    public Veicolo daEntita(Entity e) {
        if (e == null) return null;
        String s = e.getPersistentDataContainer().get(chiaveVeicolo, PersistentDataType.STRING);
        return s == null ? null : veicoli.get(UUID.fromString(s));
    }

    /** Un modello in mostra, fermo per sempre: lo toglie chi lo mette (elimina). */
    public Veicolo esponi(String tipo, Location l) {
        Tipo t = tipi.get(tipo);
        if (t == null || l.getWorld() == null) return null;
        Veicolo v = new Veicolo(this, UUID.randomUUID(), t, new UUID(0, 0), l.getWorld().getName(),
                l.getX(), l.getY(), l.getZ(), l.getYaw());
        v.esposto = true;
        v.fuori = true;
        v.targa = "ESPOSTA";
        veicoli.put(v.id, v);
        if (v.chunkCaricato()) v.spawn();
        return v;
    }

    /** Crea il libretto di un nuovo mezzo: resta in garage finche' non lo si piazza. */
    public Veicolo immatricola(String tipo, UUID proprietario, String venditore, double prezzo, String servizio) {
        Tipo t = tipi.get(tipo);
        if (t == null) return null;
        Veicolo v = new Veicolo(this, UUID.randomUUID(), t, proprietario, "", 0, 0, 0, 0);
        v.venditore = venditore;
        v.prezzo = prezzo;
        v.servizio = servizio;
        v.targa = nuovaTarga(servizio);
        v.telaio = nuovoTelaio();
        v.immatricolato = System.currentTimeMillis();
        veicoli.put(v.id, v);
        salva();
        return v;
    }

    /** Targa italiana (AB 123 CD); i mezzi delle forze hanno la loro sigla. */
    private String nuovaTarga(String servizio) {
        String sigla = switch (servizio) {
            case "polizia" -> "POLIZIA";
            case "carabinieri" -> "CC";
            case "finanza" -> "GDF";
            case "militare" -> "EI";
            default -> null;
        };
        String targa;
        do {
            targa = sigla == null ? lettere(2) + " " + cifre(3) + " " + lettere(2) : sigla + " " + lettere(1) + cifre(4);
        } while (perTarga(targa) != null);
        return targa;
    }

    private String lettere(int n) {
        return caratteri("ABCDEFGHJKLMNPRSTVWXYZ", n);
    }

    private String cifre(int n) {
        return caratteri("0123456789", n);
    }

    private String caratteri(String alfabeto, int n) {
        StringBuilder s = new StringBuilder();
        for (int i = 0; i < n; i++) s.append(alfabeto.charAt(caso.nextInt(alfabeto.length())));
        return s.toString();
    }

    /** Numero di telaio di 17 caratteri (senza I, O, Q come i telai veri). */
    private String nuovoTelaio() {
        return "ZAR" + caratteri("ABCDEFGHJKLMNPRSTUVWXYZ0123456789", 8) + cifre(6);
    }

    /** Mezzi che non si possono tirare fuori (sequestro): id -> motivo. */
    private final java.util.Map<UUID, String> blocchi = new java.util.HashMap<>();

    public void blocca(UUID id, String motivo) {
        blocchi.put(id, motivo);
    }

    public void sblocca(UUID id) {
        blocchi.remove(id);
    }

    /** Mette il veicolo nel mondo davanti al giocatore. false se non c'e' spazio. */
    public boolean piazza(Veicolo v, Player p) {
        if (v.fuori) return false;
        String motivo = blocchi.get(v.id);
        if (motivo != null) {
            p.sendMessage(net.kyori.adventure.text.Component.text(motivo, net.kyori.adventure.text.format.NamedTextColor.RED));
            return false;
        }
        float yaw = p.getLocation().getYaw();
        double r = Math.toRadians(yaw), distanza = v.tipo.lunghezza() / 2 + 2;
        Location l = p.getLocation().add(-Math.sin(r) * distanza, 0, Math.cos(r) * distanza);
        double lato = Math.toRadians(yaw + 90), meta = v.tipo.lunghezza() / 2;
        for (double f = -meta; f <= meta; f += 0.5) {          // l'auto si mette di traverso davanti a chi la chiama
            Location punto = l.clone().add(-Math.sin(lato) * f, 0.6, Math.cos(lato) * f);
            if (!punto.getBlock().isPassable() || !punto.add(0, 1, 0).getBlock().isPassable()) return false;
        }
        v.mondo = l.getWorld().getName();
        v.x = l.getX();
        v.y = l.getY();
        v.z = l.getZ();
        v.fisica.yaw = yaw + 90;
        v.fisica.vx = v.fisica.vz = v.fisica.speed = 0;
        v.fuori = true;
        v.spawn();
        salva();
        return true;
    }

    /** Riporta il veicolo in garage. false se c'e' qualcuno al volante. */
    public boolean ritira(Veicolo v) {
        if (!v.fuori || v.guidatore() != null) return false;
        v.despawn();
        v.fuori = false;
        salva();
        return true;
    }

    /** Cancella un mezzo (fine di un noleggio): scende chi c'e' sopra e il libretto sparisce. */
    public void elimina(Veicolo v) {
        v.despawn();
        veicoli.remove(v.id);
        salva();
    }

    /** Il mezzo con questo libretto, null se non c'e' piu'. */
    public Veicolo daId(UUID id) {
        return veicoli.get(id);
    }

    public void vernicia(Veicolo v, String hex) {
        v.vernicia(hex);
        salva();
    }

    Hud hud() {
        return hud;
    }

    private boolean puoUsare(Player p, Veicolo v) {
        return p.getUniqueId().equals(v.proprietario) || p.hasPermission("veicoli.admin");
    }

    // ------------------------------------------------------------------ eventi

    @EventHandler
    public void onClick(PlayerInteractEntityEvent e) {
        Veicolo v = daEntita(e.getRightClicked());
        if (v == null || e.getHand() != EquipmentSlot.HAND) return;
        e.setCancelled(true);
        Player p = e.getPlayer();
        if (p.getVehicle() != null) return;
        if (v.esposto) {
            getServer().getPluginManager().callEvent(new EsposizioneClickEvent(p, v));
            return;
        }
        VeicoloClickEvent evento = new VeicoloClickEvent(p, v);
        getServer().getPluginManager().callEvent(evento);
        if (evento.isCancelled()) return;
        if (evento.isSoloPasseggero()) {
            if (!v.saliDietro(p)) p.sendActionBar(Component.text(Veicolo.piccolo("non ci sono posti dietro."), NamedTextColor.RED));
            return;
        }
        boolean guida = !getConfig().getBoolean("solo-proprietario", true) || puoUsare(p, v);
        if (guida && v.guidatore() == null) {
            v.sali(p);
        } else if (v.guidatore() == null && !guida) {
            if (v.saliDietro(p)) return;          // senza chiavi ci si puo' sedere da passeggero e aspettare
            p.sendActionBar(Component.text(Veicolo.piccolo("non hai le chiavi di questo veicolo."), NamedTextColor.RED));
        } else if (!v.saliDietro(p) && !v.tipo.passeggeri().isEmpty()) {
            p.sendActionBar(Component.text(Veicolo.piccolo("posti finiti."), NamedTextColor.RED));
        }
    }

    @EventHandler
    public void onDanno(EntityDamageEvent e) {
        if (daEntita(e.getEntity()) != null) e.setCancelled(true);
    }

    @EventHandler
    public void onArmorStand(PlayerArmorStandManipulateEvent e) {
        if (daEntita(e.getRightClicked()) != null) e.setCancelled(true);
    }

    @EventHandler
    public void onScendi(EntityDismountEvent e) {
        if (!isEnabled() || !(e.getEntity() instanceof Player p)) return;
        Veicolo v = daEntita(e.getDismounted());
        if (v == null) return;
        // il lato da cui scendere: guida a sinistra, passeggeri dal lato del loro sedile
        double lato = v.latoDi(e.getDismounted());
        if (v.inVolo()) {        // paracadute: chi scende in volo plana
            p.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.SLOW_FALLING, 600, 0));
        }
        getServer().getScheduler().runTask(this, () -> {
            v.liberaPosti();
            v.creaCliccabile();
            double r = Math.toRadians(v.fisica.yaw), d = lato * (v.tipo.larghezza() / 2 + 0.7);
            Location l = new Location(v.world(), v.x + Math.cos(r) * d, v.y + 0.1, v.z + Math.sin(r) * d,
                    p.getLocation().getYaw(), p.getLocation().getPitch());
            if (p.isOnline() && l.getBlock().isPassable() && l.clone().add(0, 1, 0).getBlock().isPassable()) {
                p.teleport(l);
            }
        });
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        mandaPack(e.getPlayer());
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        if (e.getPlayer().getVehicle() != null && daEntita(e.getPlayer().getVehicle()) != null) {
            e.getPlayer().leaveVehicle();
        }
    }

    private void mandaPack(Player p) {
        String url = getConfig().getString("resource-pack.url", "");
        String sha1 = getConfig().getString("resource-pack.sha1", "");
        // col link ufficiale vale lo sha1 del jar: un config.yml vecchio non blocca piu' il pack nuovo
        var predefiniti = getConfig().getDefaults();
        if (predefiniti != null && url.equals(predefiniti.getString("resource-pack.url"))) {
            sha1 = predefiniti.getString("resource-pack.sha1", sha1);
        }
        manda(p, "veicoli", url, sha1, "Texture dei veicoli", true);
        manda(p, "scirocca-extra", getConfig().getString("resource-pack-extra.url", ""),
                getConfig().getString("resource-pack-extra.sha1", ""), "Veicoli e armi", false);
    }

    private void manda(Player p, String nome, String url, String sha1, String messaggio, boolean serveSha1) {
        if (url.isBlank() || serveSha1 && sha1.length() != 40) return;
        p.addResourcePack(UUID.nameUUIDFromBytes(nome.getBytes(StandardCharsets.UTF_8)), url,
                sha1.length() == 40 ? HexFormat.of().parseHex(sha1) : null, messaggio,
                getConfig().getBoolean("resource-pack.obbligatorio", false));
    }

    // ------------------------------------------------------------------ comandi

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        String sub = a.length > 0 ? a[0].toLowerCase() : "";
        if (sub.equals("dai")) {
            dai(s, a);
            return true;
        }
        if (sub.equals("lista")) {
            tipi.values().forEach(t -> s.sendMessage(Component.text(t.id() + " - " + t.nome() + " (" + t.categoria()
                    + ", " + (int) t.kmh() + " km/h, 0-100 in " + t.scatto() + " s)", NamedTextColor.YELLOW)));
            return true;
        }
        if (sub.equals("sirena") && s instanceof Player p) {
            Veicolo v = p.getVehicle() == null ? null : daEntita(p.getVehicle());
            if (v != null && v.tipo.sirena()) v.commutaSirena();
            else s.sendMessage(Component.text(Veicolo.piccolo("devi guidare un mezzo con la sirena."), NamedTextColor.RED));
            return true;
        }
        if (sub.equals("hud") && s instanceof Player p) {
            p.sendMessage(Component.text(Veicolo.piccolo(hud.commuta(p) ? "hud grafica attivata." : "hud semplice attivata."), NamedTextColor.GOLD));
            return true;
        }
        if (sub.equals("rimuovi") && s instanceof Player p && p.hasPermission("veicoli.admin")) {
            Veicolo vicino = piuVicino(p, 6);
            if (vicino != null && ritira(vicino)) s.sendMessage(Component.text("Rimesso in garage: " + vicino.targa, NamedTextColor.GREEN));
            else s.sendMessage(Component.text(Veicolo.piccolo("nessun veicolo libero vicino."), NamedTextColor.RED));
        } else {
            String staff = s.hasPermission("veicoli.staff") ? " | dai" : "";
            s.sendMessage(Component.text("/veicolo lista | sirena | hud | rimuovi" + staff, NamedTextColor.GRAY));
        }
        return true;
    }

    /** /veicolo dai <giocatore> <modello>: lo staff mette un veicolo nel garage di qualcuno. */
    private void dai(CommandSender s, String[] a) {
        if (!s.hasPermission("veicoli.staff")) {
            s.sendMessage(Component.text(Veicolo.piccolo("comando riservato allo staff."), NamedTextColor.RED));
            return;
        }
        if (a.length != 3) {
            s.sendMessage(Component.text("Uso: /veicolo dai <giocatore> <modello>", NamedTextColor.GRAY));
            return;
        }
        OfflinePlayer chi = getServer().getPlayerExact(a[1]);
        if (chi == null) chi = getServer().getOfflinePlayerIfCached(a[1]);
        if (chi == null) {
            s.sendMessage(Component.text("Giocatore mai entrato nel server: " + a[1], NamedTextColor.RED));
            return;
        }
        Veicolo v = immatricola(a[2].toLowerCase(), chi.getUniqueId(), "Staff " + s.getName(), 0, "");
        if (v == null) {
            s.sendMessage(Component.text("Modello sconosciuto: " + a[2] + " (vedi /veicolo lista)", NamedTextColor.RED));
            return;
        }
        s.sendMessage(Component.text("Hai dato " + v.tipo.nome() + " (" + v.targa + ") a " + a[1], NamedTextColor.GREEN));
        Player online = chi.getPlayer();
        if (online != null) {
            online.sendMessage(Component.text("Hai ricevuto " + v.tipo.nome() + " (" + v.targa
                    + "): lo trovi nel /garage.", NamedTextColor.GREEN));
        }
        getLogger().info(s.getName() + " ha dato " + v.tipo.id() + " " + v.targa + " a " + a[1]);
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> out = new ArrayList<>();
        boolean staff = s.hasPermission("veicoli.staff");
        if (a.length == 1) out.addAll(List.of("lista", "sirena", "hud", "rimuovi"));
        if (a.length == 1 && staff) out.add("dai");
        if (staff && a.length > 1 && a[0].equalsIgnoreCase("dai")) {
            if (a.length == 2) getServer().getOnlinePlayers().forEach(p -> out.add(p.getName()));
            if (a.length == 3) out.addAll(tipi.keySet());
        }
        String q = a[a.length - 1].toLowerCase();
        out.removeIf(x -> !x.toLowerCase().startsWith(q));
        return out;
    }
}
