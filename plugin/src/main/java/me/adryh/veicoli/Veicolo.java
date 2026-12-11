package me.adryh.veicoli;

import io.papermc.paper.entity.TeleportFlag;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextColor;
import org.bukkit.Input;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.SoundCategory;
import org.bukkit.World;
import org.bukkit.attribute.Attribute;
import org.bukkit.attribute.AttributeInstance;
import org.bukkit.block.Block;
import org.bukkit.entity.ArmorStand;
import org.bukkit.entity.Display;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Interaction;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.inventory.meta.components.CustomModelDataComponent;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.util.BoundingBox;
import org.bukkit.util.Transformation;
import org.bukkit.util.Vector;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** Un veicolo piazzato nel mondo: x,y,z e' il centro dell'auto a terra. */
public final class Veicolo {
    final UUID id;
    final Tipo tipo;
    final UUID proprietario;
    String mondo;
    double x, y, z;
    final Fisica fisica;

    private final VeicoliPlugin plugin;
    private ArmorStand base;
    private ItemDisplay corpo, forcella, barra;
    private boolean sirena, tastoSirena;
    private int lampo;
    private final List<ItemDisplay> ruote = new ArrayList<>();
    private final List<ItemDisplay> eliche = new ArrayList<>();
    private double giroElica;
    private final List<ItemDisplay> sterzanti = new ArrayList<>();
    private boolean aTerra = true;
    private Interaction cliccabile;
    private final ArmorStand[] posti;
    private double vy, pendenza;
    /** carrozzeria scelta dal meccanico (RRGGBB), null = di fabbrica. */
    String colore;
    private final Motore motore = new Motore(this);
    /** Salute del motore, serbatoio e usura delle parti, 0..100. */
    double salute = 100, benzina = 100, freni = 100, gomme = 100, batteria = 100;
    /** Libretto: targa, telaio, chi l'ha venduto, prezzo pagato, data; servizio = lavoro per i mezzi di servizio. */
    String targa = "", telaio = "", venditore = "", servizio = "";
    double prezzo;
    long immatricolato;
    /** true = e' nel mondo; false = e' in garage. */
    boolean fuori;
    /** true = auto in mostra al concessionario: non si usa, non si salva col resto. */
    boolean esposto;
    /** Elaborazione del motore: 0 = di serie, 1..3 = stage. */
    int stage;
    private int eta;

    Veicolo(VeicoliPlugin plugin, UUID id, Tipo tipo, UUID proprietario, String mondo,
            double x, double y, double z, float yaw) {
        this.plugin = plugin;
        this.id = id;
        this.tipo = tipo;
        this.proprietario = proprietario;
        this.mondo = mondo;
        this.x = x;
        this.y = y;
        this.z = z;
        this.fisica = new Fisica(tipo.kmh() * Fisica.KMH, Fisica.accelerazione(tipo.kmh(), tipo.scatto()), tipo.sterzo(), tipo.passo(),
                tipo.raggioRuota(), tipo.moto());
        this.fisica.yaw = yaw;
        this.posti = new ArmorStand[tipo.passeggeri().size()];
    }

    // ------------------------------------------------------------------ libretto (usato dagli altri plugin)

    public UUID id() { return id; }
    public boolean esposto() { return esposto; }
    public int stage() { return stage; }

    /** Stage 1/2/3: piu' velocita' massima e ripresa. */
    public void stage(int s) {
        stage = Math.max(0, Math.min(3, s));
        double kmh = tipo.kmh() * (1 + 0.08 * stage + (stage == 3 ? 0.01 : 0));
        fisica.maxSpeed = kmh * Fisica.KMH;
        fisica.accel = Fisica.accelerazione(kmh, tipo.scatto() / (1 + 0.25 * stage));
    }
    /** Sterzata non voluta, per chi guida senza saper guidare. */
    public void sbanda(double gradi) { fisica.yaw += gradi; }
    public Tipo tipo() { return tipo; }
    public UUID proprietario() { return proprietario; }
    public String targa() { return targa; }
    public String telaio() { return telaio; }
    public String venditore() { return venditore; }
    public String servizio() { return servizio; }
    public double prezzo() { return prezzo; }
    public long immatricolato() { return immatricolato; }
    public boolean fuori() { return fuori; }
    public String colore() { return colore; }
    public double salute() { return salute; }
    public double benzina() { return benzina; }
    public double freni() { return freni; }
    public double gomme() { return gomme; }
    public double batteria() { return batteria; }

    public void salute(double v) { salute = limita(v); }
    public void benzina(double v) { benzina = limita(v); }
    public void freni(double v) { freni = limita(v); }
    public void gomme(double v) { gomme = limita(v); }
    public void batteria(double v) { batteria = limita(v); }

    private static double limita(double v) {
        return Math.max(0, Math.min(100, v));
    }

    /** Velocita' del momento in km/h. */
    public double kmh() {
        return Math.abs(fisica.speed) / Fisica.KMH;
    }

    /** Porta il veicolo fermo in un altro punto (carro attrezzi). */
    public void sposta(Location l) {
        if (l.getWorld() == null) return;
        boolean altroMondo = !l.getWorld().getName().equals(mondo);
        mondo = l.getWorld().getName();
        x = l.getX();
        y = l.getY();
        z = l.getZ();
        fisica.yaw = l.getYaw();
        fisica.vx = fisica.vz = fisica.speed = 0;
        if (!spawnato()) return;
        if (altroMondo) {
            spawn();
            return;
        }
        segui(base, posizioneBase(x, y, z, fisica.yaw));
        muoviPosti();
        aggiornaModelli();
    }

    /** Nessuno al volante e (quasi) fermo. */
    public boolean parcheggiato() {
        return guidatore() == null && Math.abs(fisica.speed) < 0.02;
    }

    /** Posizione del centro dell'auto a terra, null se e' in garage. */
    public Location posizioneMondo() {
        return !fuori || world() == null ? null : new Location(world(), x, y, z, (float) fisica.yaw, 0);
    }

    World world() {
        return plugin.getServer().getWorld(mondo);
    }

    boolean spawnato() {
        return base != null && base.isValid() && corpo != null && corpo.isValid();
    }

    boolean chunkCaricato() {
        World w = world();
        return w != null && w.isChunkLoaded((int) Math.floor(x) >> 4, (int) Math.floor(z) >> 4);
    }

    /** Chi sta guidando, null se non c'e' nessuno. */
    public Player guidatore() {
        if (base == null) return null;
        for (Entity e : base.getPassengers()) {
            if (e instanceof Player p) return p;
        }
        return null;
    }

    // ------------------------------------------------------------------ entita'

    void spawn() {
        despawn();
        World w = world();
        if (w == null) return;
        Location l = posizioneBase(x, y, z, fisica.yaw);
        base = seggiolino(l, tipo.sedile()[1]);
        corpo = display(l, tipo.id());
        if (!tipo.ruoteNelModello()) {
            for (int i = 0; i < tipo.ruote().size(); i++) ruote.add(display(l, "ruota_" + tipo.id()));
            if (tipo.moto()) forcella = display(l, "forcella_" + tipo.id());
        }
        for (int i = 0; i < tipo.eliche().size(); i++) eliche.add(display(l, "elica_" + tipo.id() + "_" + i));
        for (int i = 0; i < tipo.sterzanti().size(); i++) sterzanti.add(display(l, "sterzo_" + tipo.id() + "_" + i));
        if (tipo.sirena()) barra = display(l, "sirena_" + tipo.id() + "_off");
        creaCliccabile();
        aggiornaModelli();
    }

    /** Armor stand invisibile su cui si siede un player, all'altezza del sedile. */
    private ArmorStand seggiolino(Location l, double altezza) {
        return l.getWorld().spawn(l, ArmorStand.class, a -> {
            prepara(a);
            a.setInvisible(true);
            a.setBasePlate(false);
            a.setSilent(true);
            a.setCanMove(true);
            a.setCanTick(true);
            attributo(a, Attribute.SCALE, altezza / 1.975);
            attributo(a, Attribute.GRAVITY, 0);
        });
    }

    // ------------------------------------------------------------------ passeggeri

    /** Si siede sul primo posto libero. */
    boolean saliDietro(Player p) {
        if (!spawnato()) return false;
        for (int i = 0; i < posti.length; i++) {
            if (posti[i] != null && posti[i].isValid() && !posti[i].getPassengers().isEmpty()) continue;
            if (posti[i] != null) posti[i].remove();
            double[] s = tipo.passeggeri().get(i);
            posti[i] = seggiolino(posizione(s[0], s[2]), s[1]);
            posti[i].addPassenger(p);
            p.sendActionBar(Component.text(piccolo("passeggero · shift per scendere"), NamedTextColor.GOLD));
            return true;
        }
        return false;
    }

    /** Guidatore o passeggero di questo veicolo. */
    boolean aBordo(Player p) {
        Entity sedile = p.getVehicle();
        if (sedile == null) return false;
        if (sedile.equals(base)) return true;
        for (ArmorStand a : posti) if (sedile.equals(a)) return true;
        return false;
    }

    /** -1 = scende a sinistra, +1 = a destra. */
    double latoDi(Entity seggiolino) {
        for (int i = 0; i < posti.length; i++) {
            if (seggiolino.equals(posti[i])) return tipo.passeggeri().get(i)[0] > 0 ? -1 : 1;
        }
        return 1;
    }

    void liberaPosti() {
        for (int i = 0; i < posti.length; i++) {
            if (posti[i] != null && posti[i].getPassengers().isEmpty()) {
                posti[i].remove();
                posti[i] = null;
            }
        }
    }

    private Location posizione(double u, double f) {
        double[] o = ruotaYaw(u, f, fisica.yaw);
        return new Location(world(), x + o[0], y, z + o[1], (float) fisica.yaw, 0);
    }

    private void muoviPosti() {
        for (int i = 0; i < posti.length; i++) {
            if (posti[i] == null) continue;
            double[] s = tipo.passeggeri().get(i);
            segui(posti[i], posizione(s[0], s[2]));
        }
    }

    private void segui(ArmorStand a, Location target) {
        Vector delta = target.toVector().subtract(a.getLocation().toVector());
        if (delta.lengthSquared() > 16) a.teleport(target, TeleportFlag.EntityState.RETAIN_PASSENGERS);
        else a.setVelocity(delta);
    }

    private void attributo(ArmorStand a, Attribute attr, double v) {
        AttributeInstance i = a.getAttribute(attr);
        if (i != null) i.setBaseValue(v);
    }

    private void prepara(Entity e) {
        e.setPersistent(false);
        e.setInvulnerable(true);
        e.getPersistentDataContainer().set(plugin.chiaveVeicolo, PersistentDataType.STRING, id.toString());
    }

    private ItemDisplay display(Location l, String modello) {
        Location d = l.clone();
        d.setYaw(0);
        d.setPitch(0);
        ItemDisplay display = l.getWorld().spawn(d, ItemDisplay.class, i -> {
            prepara(i);
            i.setItemStack(oggetto(modello, tinta(modello)));
            i.setBillboard(Display.Billboard.FIXED);
            i.setViewRange(2f);
        });
        base.addPassenger(display);
        return display;
    }

    /** Solo scocca e forcella hanno la vernice. */
    private String tinta(String modello) {
        return modello.equals(tipo.id()) || modello.equals("forcella_" + tipo.id()) ? colore : null;
    }

    void vernicia(String nuovo) {
        colore = nuovo;
        if (corpo != null) corpo.setItemStack(oggetto(tipo.id(), colore));
        if (forcella != null) forcella.setItemStack(oggetto("forcella_" + tipo.id(), colore));
    }

    private static ItemStack oggetto(String modello, String vernice) {
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta meta = item.getItemMeta();
        meta.setItemModel(new NamespacedKey("veicoli", modello));
        if (vernice != null) {
            CustomModelDataComponent dati = meta.getCustomModelDataComponent();
            dati.setColors(List.of(Colore.tinta(vernice)));
            meta.setCustomModelDataComponent(dati);
        }
        item.setItemMeta(meta);
        return item;
    }

    // ------------------------------------------------------------------ sirena

    void commutaSirena() {
        sirena = !sirena;
        lampo = 0;
        if (!sirena && barra != null) barra.setItemStack(oggetto("sirena_" + tipo.id() + "_off", null));
    }

    private void tickSirena() {
        if (!sirena || barra == null) return;
        if (lampo % 4 == 0) {
            barra.setItemStack(oggetto("sirena_" + tipo.id() + (lampo % 8 == 0 ? "_a" : "_b"), null));
        }
        if (lampo % 48 == 0) {
            String suono = tipo.categoria().equals("soccorso") ? "veicoli:sirena.ambulanza" : "veicoli:sirena.polizia";
            // i suoni partono dalla scocca: l'armor stand e' silent e il client li scarterebbe
            corpo.getWorld().playSound(corpo, suono, SoundCategory.MASTER, 2.0f, 1.0f);
        }
        lampo++;
    }

    void creaCliccabile() {
        if (base == null || (cliccabile != null && cliccabile.isValid())) return;
        cliccabile = base.getWorld().spawn(base.getLocation(), Interaction.class, i -> {
            prepara(i);
            i.setInteractionWidth((float) Math.max(1.4, tipo.larghezza()));
            i.setInteractionHeight(1.3f);
            i.setResponsive(true);
        });
        base.addPassenger(cliccabile);
    }

    void sali(Player p) {
        if (!spawnato() || guidatore() != null) return;
        // con i posti dietro il punto cliccabile resta, cosi' gli altri possono salire
        if (cliccabile != null && posti.length == 0) cliccabile.remove();
        base.addPassenger(p);
        p.sendMessage(riquadroComandi());
    }

    /** Il riquadro dei tasti che compare quando si sale. */
    private Component riquadroComandi() {
        String[][] tasti = switch (tipo.modo()) {
            case "aereo" -> new String[][]{{"W", "motore"}, {"S", "freno"}, {"A D", "virata"}, {"SPAZIO", "sali"}, {"CTRL", "scendi di quota"}};
            case "elicottero" -> new String[][]{{"W S", "avanti e indietro"}, {"A D", "virata"}, {"SPAZIO", "sali"}, {"CTRL", "scendi di quota"}};
            case "barca" -> new String[][]{{"W A S D", "naviga"}};
            case "bici" -> new String[][]{{"W", "pedala"}, {"S", "freno"}, {"A D", "sterza"}};
            default -> new String[][]{{"W A S D", "guida"}, {"SPAZIO", "sgommata"}};
        };
        List<String[]> tutti = new ArrayList<>(List.of(tasti));
        if (tipo.sirena()) tutti.add(new String[]{"CTRL", "sirena"});
        tutti.add(new String[]{"SHIFT", "smonta"});
        TextColor barra = TextColor.color(0xFFD23F), tasto = TextColor.color(0x3FC1FF), testo = TextColor.color(0xE6E9F2);
        var out = Component.text().append(Component.text("\n▍ ", barra))
                .append(Component.text(piccolo("comandi del veicolo"), barra));
        for (int i = 0; i < tutti.size(); i++) {
            if (i % 2 == 0) out.append(Component.text("\n▍ ", barra));
            else out.append(Component.text("   ", testo));
            out.append(Component.text("[" + tutti.get(i)[0] + "] ", tasto))
                    .append(Component.text(piccolo(tutti.get(i)[1]), testo));
        }
        return out.build();
    }

    static String piccolo(String s) {
        String normali = "abcdefghijklmnopqrstuvwxyz", piccole = "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘꞯʀꜱᴛᴜᴠᴡxʏᴢ";
        StringBuilder b = new StringBuilder(s.length());
        for (char c : s.toCharArray()) {
            int i = normali.indexOf(c);
            b.append(i < 0 ? c : piccole.charAt(i));
        }
        return b.toString();
    }

    void despawn() {
        if (base != null) base.eject();
        for (int i = 0; i < posti.length; i++) {
            if (posti[i] == null) continue;
            posti[i].eject();
            posti[i].remove();
            posti[i] = null;
        }
        for (Entity e : new Entity[]{base, corpo, forcella, barra, cliccabile}) if (e != null) e.remove();
        ruote.forEach(Entity::remove);
        ruote.clear();
        eliche.forEach(Entity::remove);
        eliche.clear();
        sterzanti.forEach(Entity::remove);
        sterzanti.clear();
        base = null;
        corpo = null;
        forcella = null;
        barra = null;
        cliccabile = null;
    }

    /** Posizione dell'armor stand: sotto il sedile di guida. */
    private Location posizioneBase(double cx, double cy, double cz, double yaw) {
        double[] o = ruotaYaw(tipo.sedile()[0], tipo.sedile()[2], yaw);
        return new Location(world(), cx + o[0], cy, cz + o[1], (float) yaw, 0);
    }

    /** Da coordinate auto (destra, avanti) a offset x/z nel mondo. */
    private static double[] ruotaYaw(double u, double f, double yaw) {
        double r = Math.toRadians(yaw);
        return new double[]{-Math.cos(r) * u - Math.sin(r) * f, -Math.sin(r) * u + Math.cos(r) * f};
    }

    // ------------------------------------------------------------------ guida

    void tick() {
        if (!spawnato()) return;
        eta++;
        Player p = guidatore();
        tickSirena();
        boolean premuto = p != null && p.getCurrentInput().isSprint();
        if (premuto && !tastoSirena && tipo.sirena()) commutaSirena();
        tastoSirena = premuto;
        boolean fermo = p == null && Math.abs(fisica.speed) < 0.005 && Math.abs(fisica.pitch) < 0.002
                && Math.abs(fisica.roll) < 0.002 && Math.abs(vy) < 0.001 && aTerra;
        if (fermo && eta % 20 != 0) {
            base.setVelocity(new Vector());
            for (ArmorStand a : posti) if (a != null) a.setVelocity(new Vector());
            return;
        }

        Input in = p != null ? p.getCurrentInput() : null;
        double prevYaw = fisica.yaw;
        boolean avanti = in != null && in.isForward(), indietro = in != null && in.isBackward();
        boolean acceso = tipo.bici() ? salute > 0
                : salute > 0 && batteria > 3 && (benzina > 0 || !plugin.getConfig().getBoolean("carburante", true));
        if (tipo.vola() || tipo.barca()) {
            tickMezzo(p, in, acceso, prevYaw);
            return;
        }
        fisica.aderenza = 0.55 + 0.45 * gomme / 100;
        fisica.frenata = 0.45 + 0.55 * freni / 100;
        if (!acceso) {                       // motore spento: si puo' solo frenare
            avanti &= fisica.speed < -0.02;
            indietro &= fisica.speed > 0.02;
        }
        fisica.tick(avanti, indietro,
                in != null && in.isLeft(), in != null && in.isRight(), acceso && in != null && in.isJump());
        guasti();
        if (p != null && acceso && !tipo.bici()) consuma(avanti || indietro);
        if (p != null && !tipo.bici()) usura(indietro);

        avanza(prevYaw);
        altezza();

        segui(base, posizioneBase(x, y, z, fisica.yaw));
        muoviPosti();

        aggiornaModelli();
        effetti();
        if (!tipo.bici()) {
            motore.tick(corpo, p, avanti || indietro, acceso, eta);
            if (p != null && eta % 2 == 0) plugin.hud().mostra(p, this, motore);
        } else if (p != null && eta % 4 == 0) {
            p.sendActionBar(Component.text(Math.round(Math.abs(fisica.speed) / Fisica.KMH) + " km/h", NamedTextColor.WHITE));
        }
    }

    /** Barche, aerei ed elicotteri: la quota la decidono l'acqua o chi pilota. */
    private void tickMezzo(Player p, Input in, boolean acceso, double prevYaw) {
        boolean w = in != null && acceso && in.isForward(), s = in != null && in.isBackward();
        boolean a = in != null && in.isLeft(), d = in != null && in.isRight();
        boolean su = in != null && acceso && in.isJump(), giu = in != null && in.isSprint();
        guasti();
        if (tipo.barca()) {
            fisica.tickBarca(w, s && acceso, a, d);
        } else if (p == null && !aTerra) {            // senza pilota scende piano da solo
            fisica.tickAereo(false, false, false, false, false, true, true);
            fisica.salita = -0.18;
        } else if (tipo.modo().equals("aereo")) {
            fisica.tickAereo(w, s, a, d, su, giu, !aTerra);
        } else {
            fisica.tickElicottero(w, s && acceso, a, d, su, giu || !acceso);
        }
        if (p != null && acceso) {
            consuma(w || su);
            batteria = limita(batteria - 0.00018);
        }
        pendenza = 0;
        avanza(prevYaw);
        if (tipo.barca()) galleggia();
        else quota();
        giroElica += p != null && acceso ? 0.9 : aTerra ? 0 : 0.5;

        segui(base, posizioneBase(x, y, z, fisica.yaw));
        muoviPosti();
        aggiornaModelli();
        motore.tick(corpo, p, tipo.vola() ? p != null : w || s, acceso, eta);
        if (p != null && eta % 4 == 0) {
            String testo = Math.round(Math.abs(fisica.speed) / Fisica.KMH) + " km/h";
            if (tipo.vola()) testo += "  quota " + Math.round(y - Math.max(suoloSotto(), world().getSeaLevel()));
            else if (Double.isNaN(acqua(x, z))) testo = "Metti la barca in acqua";
            testo += "  serbatoio " + Math.round(benzina) + "%";
            p.sendActionBar(Component.text(testo, NamedTextColor.WHITE));
        }
    }

    boolean inVolo() {
        return tipo.vola() && !aTerra;
    }

    private double suoloSotto() {
        return world().getHighestBlockYAt((int) Math.floor(x), (int) Math.floor(z)) + 1;
    }

    /** Altezza del pelo dell'acqua sotto un punto, NaN se non c'e' acqua. */
    private double acqua(double px, double pz) {
        World w = world();
        int bx = (int) Math.floor(px), bz = (int) Math.floor(pz);
        if (!w.isChunkLoaded(bx >> 4, bz >> 4)) return Double.NaN;
        for (int by = (int) Math.floor(y) + 1; by >= (int) Math.floor(y) - 4; by--) {
            Block b = w.getBlockAt(bx, by, bz);
            if (b.getType() == Material.WATER) return by + 0.875;
            if (b.getType().isSolid()) return Double.NaN;
        }
        return Double.NaN;
    }

    private void galleggia() {
        double pelo = acqua(x, z);
        if (Double.isNaN(pelo)) {
            fisica.vx *= 0.6;
            fisica.vz *= 0.6;
            fisica.speed *= 0.6;
            if (cadendo()) gravita();
            else vy = 0;
            aTerra = vy == 0;
        } else {
            double meta = pelo - 0.55;
            vy = 0;
            y += Fisica.clamp(meta - y, -0.35, 0.25);
            aTerra = Math.abs(meta - y) < 0.01;
        }
    }

    private void quota() {
        double pelo = acqua(x, z), suolo = terreno()[0];
        double fondo = Double.isNaN(pelo) ? suolo : Math.max(suolo, pelo);
        double ny = y + fisica.salita;
        if (fisica.salita <= 0 && ny <= fondo + 0.001) {
            if (fisica.salita < -0.28) danno(6);
            y = fondo;
            fisica.salita = 0;
            aTerra = true;
            return;
        }
        if (fisica.salita > 0) {
            Block sopra = world().getBlockAt((int) Math.floor(x), (int) Math.floor(ny + tipo.altezzaTetto()), (int) Math.floor(z));
            if (!sopra.isPassable() || ny > 310) {
                fisica.salita = 0;
                return;
            }
        }
        y = ny;
        aTerra = y <= fondo + 0.05;
    }

    // ------------------------------------------------------------------ guasti e benzina

    boolean sirena() {
        return sirena;
    }

    float volumeMotori() {
        return (float) Math.max(0, plugin.getConfig().getDouble("volume-motori", 1.0));
    }

    private void danno(double quanto) {
        if (!plugin.getConfig().getBoolean("danni", true) || quanto <= 0) return;
        double prima = salute;
        salute = Math.max(0, salute - Math.min(40, quanto));
        Player p = guidatore();
        if (p == null) return;
        if (salute == 0 && prima > 0) p.sendMessage(Component.text("⚠ " + piccolo("motore rotto! chiama il meccanico."), NamedTextColor.RED));
        else if (salute < 50 && prima >= 50) p.sendMessage(Component.text("⚠ " + piccolo("motore danneggiato: l'auto perde potenza."), NamedTextColor.GOLD));
    }

    /** Un motore malconcio non raggiunge piu' la velocita' massima e fuma dal cofano. */
    private void guasti() {
        if (salute >= 50) return;
        double limite = fisica.maxSpeed * (salute < 25 ? 0.45 : 0.75);
        if (Math.abs(fisica.speed) > limite) {
            fisica.vx *= 0.96;
            fisica.vz *= 0.96;
        }
        if (eta % (salute < 25 ? 2 : 6) == 0) {
            double[] o = ruotaYaw(0, tipo.lunghezza() * 0.38, fisica.yaw);
            world().spawnParticle(Particle.CAMPFIRE_COSY_SMOKE, x + o[0], y + 0.9, z + o[1], 0, 0, 0.05, 0, 1);
        }
    }

    /** Guidando si consumano gomme (di piu' in derapata), freni e un po' la batteria. */
    private void usura(boolean freno) {
        if (!plugin.getConfig().getBoolean("usura", true)) return;
        double v = Math.abs(fisica.speed);
        gomme = limita(gomme - (fisica.drifting || fisica.burnout ? 0.006 : 0.00012 * v));
        if (freno && v > 0.2 && fisica.speed > 0) freni = limita(freni - 0.004 * v);
        batteria = limita(batteria - 0.00018);
    }

    private void consuma(boolean gas) {
        if (!plugin.getConfig().getBoolean("carburante", true)) return;
        // a tavoletta il pieno dura circa 20 minuti
        double passo = (gas ? 0.0006 + 0.0035 * motore.giri() : 0.0004) * plugin.getConfig().getDouble("consumo", 1.0);
        double prima = benzina;
        benzina = Math.max(0, benzina - passo);
        Player p = guidatore();
        if (p != null && benzina == 0 && prima > 0) p.sendMessage(Component.text("⚠ " + piccolo("sei rimasto senza benzina!"), NamedTextColor.RED));
    }

    private void avanza(double prevYaw) {
        World w = world();
        boolean terrestre = !tipo.vola() && !tipo.barca();
        if (terrestre && w.getBlockAt((int) Math.floor(x), (int) Math.floor(y + 0.4), (int) Math.floor(z)).isLiquid()) {
            fisica.vx *= 0.85;
            fisica.vz *= 0.85;
        }

        // ad alta velocita' si avanza a passi corti, cosi' non si attraversano i muri
        int passi = Math.max(1, (int) Math.ceil(Math.hypot(fisica.vx, fisica.vz) / 0.45));
        double yawNuovo = fisica.yaw;
        double yawPrima = prevYaw;
        if (terrestre && cadendo()) gravita();
        for (int i = 1; i <= passi; i++) {
            double yawPasso = prevYaw + (yawNuovo - prevYaw) * i / passi;
            double nx = x + fisica.vx / passi, nz = z + fisica.vz / passi;
            if (urti(nx, nz, yawPasso) > urti(x, z, yawPrima) || aRiva(nx, nz, yawPasso)) {
                double forza = Math.abs(fisica.speed);
                fisica.yaw = yawPrima;
                fisica.stop(0.2);
                if (forza > 0.25) {
                    w.playSound(base.getLocation(), "veicoli:urto", org.bukkit.SoundCategory.MASTER, 0.9f, 1.0f);
                    danno((forza - 0.2) * 18);
                    gomme = limita(gomme - forza * 2);
                }
                break;
            }
            x = nx;
            z = nz;
            yawPrima = yawPasso;
            if (!tipo.barca()) scalaGradino(passi);
        }
    }

    /** La barca non esce dall'acqua: si ferma quando la prua arriverebbe sulla riva. */
    private boolean aRiva(double nx, double nz, double yaw) {
        if (!tipo.barca() || Double.isNaN(acqua(x, z))) return false;
        double[] o = ruotaYaw(0, Math.copySign(tipo.lunghezza() / 2, fisica.speed), yaw);
        return Double.isNaN(acqua(nx + o[0], nz + o[1])) && !Double.isNaN(acqua(x + o[0], z + o[1]));
    }

    /** Terreno sotto il centro dell'auto e sotto le ruote: {altezza, davanti, dietro}. */
    private double[] terreno() {
        double davanti = -1e9, dietro = -1e9;
        for (Tipo.Ruota r : tipo.ruote()) {
            double[] o = ruotaYaw(r.u(), r.f(), fisica.yaw);
            double g = suolo(x + o[0], z + o[1]);
            if (r.anteriore()) davanti = Math.max(davanti, g);
            else dietro = Math.max(dietro, g);
        }
        return new double[]{Math.max((davanti + dietro) / 2, suolo(x, z)), davanti, dietro};
    }

    private boolean cadendo() {
        return terreno()[0] < y - 0.001;
    }

    private void gravita() {
        vy = Math.max(vy - 0.08, -1.2);
        y = Math.max(terreno()[0], y + vy);
    }

    /** Sale i gradini da 1 blocco man mano che avanza. */
    private void scalaGradino(int passi) {
        double target = terreno()[0];
        if (target > y) y += Math.min(Math.max(0.35, 1.0 / passi), target - y);
    }

    private void altezza() {
        double[] t = terreno();
        double davanti = t[1], dietro = t[2];
        if (t[0] >= y - 0.001) {
            vy = 0;
            if (Math.hypot(fisica.vx, fisica.vz) < 0.001) y += Math.min(0.35, t[0] - y);
        }
        double slope = Math.atan2(Fisica.clamp(davanti - dietro, -1.2, 1.2), tipo.passo());
        pendenza += (slope - pendenza) * 0.35;
    }

    private double suolo(double px, double pz) {
        World w = world();
        int bx = (int) Math.floor(px), bz = (int) Math.floor(pz);
        if (!w.isChunkLoaded(bx >> 4, bz >> 4)) return y;
        double limite = y + 1.05;
        for (int by = (int) Math.floor(limite); by >= (int) Math.floor(y) - 3; by--) {
            Block b = w.getBlockAt(bx, by, bz);
            double top = -1e9;
            for (BoundingBox box : b.getCollisionShape().getBoundingBoxes()) {
                double lx = px - bx, lz = pz - bz, t = by + box.getMaxY();
                if (lx >= box.getMinX() && lx <= box.getMaxX() && lz >= box.getMinZ() && lz <= box.getMaxZ()
                        && t <= limite) top = Math.max(top, t);
            }
            if (top > -1e8) return top;
        }
        return y - 3;
    }

    /** Quanti punti del perimetro sono dentro un muro. */
    private int urti(double cx, double cz, double yaw) {
        double hw = tipo.larghezza() / 2, hl = tipo.lunghezza() / 2;
        int n = 0;
        for (double u : new double[]{-hw, 0, hw}) {
            for (double f : new double[]{-hl, -hl / 2, 0, hl / 2, hl}) {
                double[] o = ruotaYaw(u, f, yaw);
                if (muro(cx + o[0], cz + o[1])) n++;
            }
        }
        return n;
    }

    private boolean muro(double px, double pz) {
        World w = world();
        int bx = (int) Math.floor(px), bz = (int) Math.floor(pz);
        if (!w.isChunkLoaded(bx >> 4, bz >> 4)) return true;
        double basso = y + 1.05, alto = y + 1.6;
        for (int by = (int) Math.floor(y); by <= (int) Math.floor(alto); by++) {
            for (BoundingBox box : w.getBlockAt(bx, by, bz).getCollisionShape().getBoundingBoxes()) {
                double lx = px - bx, lz = pz - bz;
                if (lx >= box.getMinX() && lx <= box.getMaxX() && lz >= box.getMinZ() && lz <= box.getMaxZ()
                        && by + box.getMaxY() > basso && by + box.getMinY() < alto) return true;
            }
        }
        return false;
    }

    // ------------------------------------------------------------------ grafica

    private void aggiornaModelli() {
        float yaw = (float) -Math.toRadians(fisica.yaw);
        float pitch = (float) -(fisica.pitch + pendenza);
        float roll = (float) fisica.roll;
        float spin = (float) fisica.spin;
        float sterzo = (float) -Math.toRadians(fisica.steer);
        float pivot = (float) tipo.pivot();

        Quaternionf soloYaw = new Quaternionf().rotationY(yaw);
        Quaternionf scocca = new Quaternionf(soloYaw).rotateX(pitch).rotateZ(roll);

        // origine delle translation = punto dove siedono i passeggeri
        Vector3f sedile = soloYaw.transform(new Vector3f((float) -tipo.sedile()[0], 0, (float) tipo.sedile()[2]));
        sedile.y = (float) tipo.sedile()[1];

        float scala = (float) tipo.scala();
        Vector3f centro = new Vector3f(0, pivot, (float) tipo.avanti());
        // le moto col modello intero si piegano attorno al punto a terra, non al centro della scocca
        Vector3f posto = tipo.moto() && tipo.ruoteNelModello() ? scocca.transform(centro) : soloYaw.transform(centro);
        imposta(corpo, new Vector3f(posto).sub(sedile), scocca, scala);
        if (barra != null) imposta(barra, new Vector3f(0, pivot, 0).sub(sedile), scocca, 2);

        for (int i = 0; i < sterzanti.size(); i++) {      // ruote davanti staccate dal modello
            double[] w = tipo.sterzanti().get(i);
            Vector3f pos = scocca.transform(new Vector3f((float) w[0], (float) w[1], (float) w[2])).add(posto);
            imposta(sterzanti.get(i), pos.sub(sedile), new Quaternionf(scocca).rotateY(sterzo), scala);
        }

        for (int i = 0; i < ruote.size(); i++) {
            Tipo.Ruota r = tipo.ruote().get(i);
            Vector3f pos = soloYaw.transform(new Vector3f((float) -r.u(),
                    (float) (r.y() + Math.tan(pendenza) * r.f()), (float) r.f()));
            Quaternionf q = new Quaternionf().rotationY(yaw + (r.anteriore() ? sterzo : 0));
            if (tipo.moto()) q.rotateZ(roll);
            q.rotateX(spin);
            imposta(ruote.get(i), pos.sub(sedile), q, scala);
        }

        for (int i = 0; i < eliche.size(); i++) {
            Tipo.Elica e = tipo.eliche().get(i);
            Vector3f pos = scocca.transform(new Vector3f((float) e.x(), (float) e.y(), (float) e.z()))
                    .add(soloYaw.transform(new Vector3f(0, pivot, (float) tipo.avanti())));
            Quaternionf q = new Quaternionf(scocca);
            float giro = (float) giroElica;
            switch (e.asse()) {
                case "x" -> q.rotateX(giro);
                case "y" -> q.rotateY(giro);
                default -> q.rotateZ(giro);
            }
            imposta(eliche.get(i), pos.sub(sedile), q, scala);
        }

        if (forcella != null) {
            Vector3f asse = new Vector3f(0, 0, (float) tipo.ruote().get(0).f());
            Vector3f pos = scocca.transform(asse).add(0, pivot, 0);
            imposta(forcella, pos.sub(sedile), new Quaternionf(scocca).rotateY(sterzo), 2);
        }
    }

    private void imposta(ItemDisplay d, Vector3f translation, Quaternionf rotazione, float scala) {
        d.setInterpolationDelay(0);
        d.setInterpolationDuration(2);
        d.setTransformation(new Transformation(translation, rotazione, new Vector3f(scala, scala, scala), new Quaternionf()));
    }

    private void effetti() {
        World w = world();
        if (fisica.drifting || fisica.burnout) {
            for (Tipo.Ruota r : tipo.ruote()) {
                if (r.anteriore()) continue;
                double[] o = ruotaYaw(r.u(), r.f(), fisica.yaw);
                w.spawnParticle(Particle.CAMPFIRE_COSY_SMOKE, x + o[0], y + 0.15, z + o[1], 0,
                        0, 0.03, 0, 1);
                w.spawnParticle(Particle.CLOUD, x + o[0], y + 0.1, z + o[1], 3, 0.1, 0.05, 0.1, 0.01);
            }
        }
    }
}
