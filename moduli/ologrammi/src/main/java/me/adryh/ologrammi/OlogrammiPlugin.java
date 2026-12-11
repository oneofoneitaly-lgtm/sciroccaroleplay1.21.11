package me.adryh.ologrammi;

import me.adryh.base.Testo;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.TextComponent;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.World;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Display;
import org.bukkit.entity.Player;
import org.bukkit.entity.TextDisplay;
import org.bukkit.plugin.Plugin;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.Transformation;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Ologrammi fissi (non girano col giocatore) e leggibili da tutte e due le parti. Si salvano in
 * ologrammi.yml; le entita' non vengono scritte nel mondo e si ricreano quando il chunk e' caricato.
 */
public final class OlogrammiPlugin extends JavaPlugin {
    private static final String PRIMO = "benvenuto";
    private static final String TESTO_PRIMO =
            "BENVENUTO SU SCIROCCA|Prosegui dritto per il noleggio|⬆ ⬆ ⬆|Buon divertimento in citta'!";
    /** Un ologramma per ogni tappa del tutorial: chiave in tutorial.yml, altezza, testo. */
    private record Tappa(String chiave, double su, String testo) {}

    private static final List<Tappa> TUTORIAL = List.of(
            new Tappa("arrivo", 2.6, "AEROPORTO DI SCIROCCA|Benvenuto!|Segui le frecce verdi per terra"),
            new Tappa("npc.dogana", 2.7, "1 · CONTROLLO DOCUMENTI|Parla con il doganiere"),
            new Tappa("scanner", 3.4, "2 · CONTROLLO SICUREZZA|Passa dentro lo scanner"),
            new Tappa("npc.carabiniere1", 2.7, "3 · CARABINIERI|Fermati per il controllo"),
            new Tappa("npc.turista", 2.7, "4 · CONSIGLI|Fai due chiacchiere con il turista"),
            new Tappa("npc.business", 2.7, "5 · AFFARI|L'imprenditore ha una proposta"),
            new Tappa("npc.informatore", 2.7, "6 · DALLA STRADA|Ascolta l'informatore"),
            new Tappa("porta", 3.6, "7 · USCITA|Benvenuto in città!|Il noleggio auto è qui fuori"));

    /** Scritte pronte per l'aeroporto, da mettere dove si vuole. */
    private static final Map<String, String> PRONTI = pronti();

    private static Map<String, String> pronti() {
        Map<String, String> m = new LinkedHashMap<>();
        m.put("partenze", "PARTENZE|Imbarco ai gate A e B|⬆");
        m.put("arrivi", "ARRIVI|Benvenuti a Scirocca");
        m.put("gate", "GATE|Tieni pronto il biglietto");
        m.put("sicurezza", "CONTROLLO SICUREZZA|Vietati armi e liquidi|Attendi il tuo turno");
        m.put("dogana", "DOGANA|Documenti in mano, grazie");
        m.put("bagagli", "RITIRO BAGAGLI|Non lasciare valigie incustodite");
        m.put("info", "INFORMAZIONI|Hai bisogno di aiuto?|Chiedi allo staff");
        m.put("noleggio", "NOLEGGIO AUTO|Prosegui dritto|⬆ ⬆ ⬆");
        m.put("taxi", "TAXI|Aspetta qui fuori");
        m.put("bagni", "BAGNI|Toilette");
        m.put("riservato", "ACCESSO RISERVATO|Solo personale autorizzato");
        m.put("fumo", "VIETATO FUMARE|In tutto l'aeroporto");
        return m;
    }

    private File file;
    private YamlConfiguration dati;
    private final Map<String, List<TextDisplay>> vivi = new HashMap<>();

    @Override
    public void onEnable() {
        getDataFolder().mkdirs();
        file = new File(getDataFolder(), "ologrammi.yml");
        dati = YamlConfiguration.loadConfiguration(file);
        getServer().getScheduler().runTaskTimer(this, this::controlla, 40L, 40L);
    }

    @Override
    public void onDisable() {
        vivi.values().forEach(l -> l.forEach(TextDisplay::remove));
        vivi.clear();
    }

    private void controlla() {
        for (String nome : dati.getKeys(false)) {
            List<TextDisplay> l = vivi.get(nome);
            if (l != null && l.stream().allMatch(TextDisplay::isValid)) continue;
            mostra(nome);
        }
    }

    private void nascondi(String nome) {
        List<TextDisplay> l = vivi.remove(nome);
        if (l != null) l.forEach(TextDisplay::remove);
    }

    private void mostra(String nome) {
        nascondi(nome);
        ConfigurationSection s = dati.getConfigurationSection(nome);
        if (s == null) return;
        Location dove = s.getLocation("dove");
        if (dove == null || dove.getWorld() == null
                || !dove.getWorld().isChunkLoaded(dove.getBlockX() >> 4, dove.getBlockZ() >> 4)) return;
        Component testo = componi(s.getString("testo", nome));
        float grande = (float) s.getDouble("grandezza", 1);
        List<TextDisplay> l = new ArrayList<>();
        // due facce schiena contro schiena: si legge da davanti e da dietro
        for (float giro : new float[]{0, 180}) {
            Location faccia = dove.clone();
            faccia.setYaw(dove.getYaw() + giro);
            faccia.setPitch(0);
            l.add(dove.getWorld().spawn(faccia, TextDisplay.class, d -> {
                d.setPersistent(false);
                d.text(testo);
                d.setBillboard(Display.Billboard.FIXED);
                d.setLineWidth(1000);
                d.setBrightness(new Display.Brightness(15, 15));
                d.setShadowed(true);
                d.setDefaultBackground(false);
                d.setBackgroundColor(Color.fromARGB(0, 0, 0, 0));        // solo le scritte
                d.setTransformation(new Transformation(new Vector3f(), new Quaternionf(),
                        new Vector3f(grande, grande, grande), new Quaternionf()));
            }));
        }
        vivi.put(nome, l);
    }

    /** Prima riga: titolo dorato; le altre bianche. Le righe si separano con | */
    private static Component componi(String testo) {
        String[] righe = testo.split("\\|");
        TextComponent.Builder out = Component.text();
        for (int i = 0; i < righe.length; i++) {
            if (i > 0) out.append(Component.newline());
            String riga = " " + righe[i].trim() + " ";
            out.append(i == 0
                    ? Component.text(riga, TextColor.color(0xFFC446)).decorate(TextDecoration.BOLD)
                    : Component.text(riga, TextColor.color(0xE8F6FF)));
        }
        return out.build();
    }

    private void salva() {
        try {
            dati.save(file);
        } catch (IOException e) {
            getLogger().warning("ologrammi.yml non salvato: " + e.getMessage());
        }
    }

    /** Mette un ologramma sopra ogni punto del tutorial gia' impostato (si puo' rifare dopo gli spostamenti). */
    private void tutorial(Player p, boolean togli) {
        Plugin tutorial = getServer().getPluginManager().getPlugin("SciroccaTutorial");
        YamlConfiguration punti = tutorial == null ? new YamlConfiguration()
                : YamlConfiguration.loadConfiguration(new File(tutorial.getDataFolder(), "tutorial.yml"));
        int messi = 0;
        List<String> mancano = new ArrayList<>();
        for (Tappa t : TUTORIAL) {
            String nome = "tut_" + t.chiave().replace("npc.", "");
            if (togli) {
                dati.set(nome, null);
                nascondi(nome);
                continue;
            }
            Location dove = leggi(punti.getString(t.chiave()));
            if (dove == null) {
                mancano.add(t.chiave().replace("npc.", "npc "));
                continue;
            }
            // all'arrivo la scritta sta 4 blocchi davanti a chi atterra, non in faccia
            if (t.chiave().equals("arrivo")) dove.add(dove.getDirection().multiply(4));
            dove.add(0, t.su(), 0);
            dati.set(nome + ".dove", dove);
            if (!dati.isSet(nome + ".testo")) dati.set(nome + ".testo", t.testo());
            mostra(nome);
            messi++;
        }
        salva();
        if (togli) {
            dillo(p, "ologrammi del tutorial tolti");
            return;
        }
        dillo(p, "ologrammi del tutorial piazzati: " + messi);
        if (!mancano.isEmpty()) {
            p.sendMessage(Testo.msg("mancano ancora: " + String.join(", ", mancano), Testo.ORO));
        }
    }

    /** Formato di tutorial.yml: mondo;x;y;z;yaw */
    private Location leggi(String s) {
        if (s == null) return null;
        String[] v = s.split(";");
        World w = getServer().getWorld(v[0]);
        return w == null ? null : new Location(w, Double.parseDouble(v[1]), Double.parseDouble(v[2]),
                Double.parseDouble(v[3]), Float.parseFloat(v[4]), 0);
    }

    /** Dove sta il giocatore, rivolto verso di lui. */
    private static Location davanti(Player p, double su) {
        Location l = p.getLocation().add(0, su, 0);
        l.setYaw(Math.round((l.getYaw() + 180f) / 45f) * 45f);
        l.setPitch(0);
        return l;
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (!(s instanceof Player p)) return true;
        String azione = a.length > 0 ? a[0].toLowerCase() : "";
        String nome = a.length > 1 ? a[1].toLowerCase().replaceAll("[^a-z0-9_-]", "") : "";
        String testo = a.length > 2 ? String.join(" ", Arrays.copyOfRange(a, 2, a.length)) : "";
        boolean esiste = !nome.isEmpty() && dati.isConfigurationSection(nome);

        if (azione.equals("tutorial")) {
            tutorial(p, nome.equals("togli"));
        } else if (azione.equals("pronto")) {
            if (!PRONTI.containsKey(nome)) {
                dillo(p, "scritte pronte: " + String.join(", ", PRONTI.keySet()));
            } else {
                String nuovo = nome;
                for (int i = 2; dati.isConfigurationSection(nuovo); i++) nuovo = nome + i;
                dati.set(nuovo + ".dove", davanti(p, 1.2));
                dati.set(nuovo + ".testo", PRONTI.get(nome));
                salva();
                mostra(nuovo);
                dillo(p, "ologramma " + nuovo + " creato");
            }
        } else if (azione.equals("benvenuto")) {
            dati.set(PRIMO + ".dove", davanti(p, 1.2));
            if (!dati.isSet(PRIMO + ".testo")) dati.set(PRIMO + ".testo", TESTO_PRIMO);
            salva();
            mostra(PRIMO);
            dillo(p, "ologramma di benvenuto piazzato");
        } else if (azione.equals("crea") && !nome.isEmpty() && !testo.isEmpty() && !esiste) {
            dati.set(nome + ".dove", davanti(p, 1.2));
            dati.set(nome + ".testo", testo);
            salva();
            mostra(nome);
            dillo(p, "ologramma " + nome + " creato");
        } else if (azione.equals("testo") && esiste && !testo.isEmpty()) {
            dati.set(nome + ".testo", testo);
            salva();
            mostra(nome);
            dillo(p, "testo cambiato");
        } else if (azione.equals("sposta") && esiste) {
            dati.set(nome + ".dove", davanti(p, 1.2));
            salva();
            mostra(nome);
            dillo(p, "spostato qui");
        } else if (azione.equals("grandezza") && esiste && testo.matches("\\d+(\\.\\d+)?")) {
            dati.set(nome + ".grandezza", Math.max(0.3, Math.min(5, Double.parseDouble(testo))));
            salva();
            mostra(nome);
            dillo(p, "grandezza cambiata");
        } else if (azione.equals("togli") && esiste) {
            dati.set(nome, null);
            salva();
            nascondi(nome);
            dillo(p, "ologramma tolto");
        } else if (azione.equals("lista")) {
            dillo(p, dati.getKeys(false).isEmpty() ? "nessun ologramma" : String.join(", ", dati.getKeys(false)));
        } else {
            p.sendMessage(Testo.msg("/ologramma tutorial [togli] | pronto <tipo> | benvenuto", Testo.ORO));
            p.sendMessage(Testo.msg("/ologramma crea <nome> <riga1|riga2> | testo <nome> <testo>", Testo.ORO));
            p.sendMessage(Testo.msg("/ologramma sposta <nome> | grandezza <nome> <numero> | togli <nome> | lista", Testo.ORO));
        }
        return true;
    }

    private static void dillo(Player p, String s) {
        p.sendMessage(Testo.msg(s, Testo.VERDE));
    }
}
