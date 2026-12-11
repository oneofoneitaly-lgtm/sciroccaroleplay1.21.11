package me.adryh.motorizzazione;

import me.adryh.base.Esposti;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Riquadri;
import me.adryh.base.Testo;
import me.adryh.veicoli.Tipo;
import me.adryh.veicoli.Veicolo;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Location;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerQuitEvent;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** L'esame: prima il quiz di teoria, poi la guida tra i coni. */
final class Scuola implements Listener {
    /** domanda, risposta giusta, due sbagliate */
    private static final String[][] QUIZ = {
            {"Col semaforo rosso", "Ti fermi", "Acceleri", "Suoni e passi"},
            {"Limite in citta'", "50 km/h", "90 km/h", "130 km/h"},
            {"Limite in autostrada", "130 km/h", "50 km/h", "200 km/h"},
            {"Davanti alle strisce con un pedone", "Dai la precedenza", "Passi prima tu", "Lampeggi"},
            {"A un incrocio senza segnali", "Precedenza a destra", "Precedenza a sinistra", "Passa il piu' veloce"},
            {"La linea continua", "Non si supera", "Si supera sempre", "E' un parcheggio"},
            {"Il segnale di stop", "Ci si ferma sempre", "Si rallenta soltanto", "Vale solo di notte"},
            {"Al volante dopo aver bevuto", "Non si guida", "Si guida piano", "Si apre il finestrino"},
            {"La cintura di sicurezza", "Sempre allacciata", "Solo in autostrada", "E' facoltativa"},
            {"Arriva un'ambulanza in sirena", "Lasci passare", "Le fai la gara", "Ti fermi in mezzo"},
    };

    private final class Esame {
        final Veicolo auto;
        final List<Location> giro;
        final long fine = System.currentTimeMillis() + 300_000;
        int punto, errori;
        long pausa, sceso;
        double salute;

        Esame(Veicolo auto, List<Location> giro) {
            this.auto = auto;
            this.giro = giro;
            salute = auto.salute();
        }
    }

    private final MotorizzazionePlugin plugin;
    private final Map<UUID, Esame> esami = new HashMap<>();

    Scuola(MotorizzazionePlugin plugin) {
        this.plugin = plugin;
        // auto d'esame rimaste fuori da un riavvio brusco
        for (String id : plugin.dati.getStringList("auto-esame")) {
            Veicolo v = plugin.veicoli.daId(UUID.fromString(id));
            if (v != null) plugin.veicoli.elimina(v);
        }
        plugin.dati.set("auto-esame", null);
        plugin.salva();
    }

    private boolean patente(UUID u) {
        return plugin.dati.isSet("patenti." + u);
    }

    private double costo() {
        return plugin.getConfig().getDouble("patente.costo", 300);
    }

    private List<Location> percorso() {
        return plugin.punti.tutti().stream()
                .filter(id -> "checkpoint".equals(plugin.punti.dati(id).getString("tipo")))
                .sorted(Comparator.comparingLong(id -> plugin.punti.dati(id).getLong("n")))
                .map(plugin.punti::dove).toList();
    }

    void istruttore(Player p) {
        if (patente(p.getUniqueId())) {
            p.sendMessage(Testo.msg("hai gia' la patente", Testo.VERDE));
            return;
        }
        if (esami.containsKey(p.getUniqueId())) return;
        plugin.tutorial.dialogo(p, "istruttore", List.of("Vuoi la patente?", "Teoria e poi guida.", "Costa " + (int) costo() + " euro."), true, si -> {
            if (!si) return;
            if (percorso().size() < 2) {
                p.sendMessage(Testo.msg("il percorso d'esame non c'e' ancora (/scuola punto)", Testo.ROSSO));
                return;
            }
            if (!plugin.base.banca().preleva(p.getUniqueId(), costo())) {
                p.sendMessage(Testo.msg("non hai abbastanza soldi", Testo.ROSSO));
                return;
            }
            List<String[]> domande = new ArrayList<>(List.of(QUIZ));
            Collections.shuffle(domande);
            domanda(p, domande.subList(0, 5), 0, 0);
        });
    }

    private void domanda(Player p, List<String[]> domande, int n, int sbagli) {
        if (n >= domande.size()) {
            p.closeInventory();
            if (sbagli > 1) {
                p.sendMessage(Testo.msg("teoria non superata: " + sbagli + " errori. riprova", Testo.ROSSO));
                p.playSound(p.getLocation(), Sound.ENTITY_VILLAGER_NO, 1f, 1f);
            } else {
                p.sendMessage(Testo.msg("teoria superata! ora la guida", Testo.VERDE));
                guida(p);
            }
            return;
        }
        String[] q = domande.get(n);
        Menu m = new Menu("quiz", "domanda " + (n + 1) + " di " + domande.size());
        m.metti(m.casella("domanda"), Oggetti.icona("patente_card", Testo.t(q[0], Testo.ORO)));
        List<Integer> ordine = new ArrayList<>(List.of(1, 2, 3));
        Collections.shuffle(ordine);
        String[] zone = {"a", "b", "c"};
        for (int i = 0; i < 3; i++) {
            int scelta = ordine.get(i);
            for (int casella : m.zona(zone[i])) {
                m.metti(casella, Oggetti.vuoto(Testo.t(q[scelta], NamedTextColor.WHITE)),
                        c -> domanda(p, domande, n + 1, sbagli + (scelta == 1 ? 0 : 1)));
            }
        }
        // le risposte si leggono anche senza passarci sopra
        p.sendMessage(Testo.msg(q[0] + "?  A) " + q[ordine.get(0)] + "  B) " + q[ordine.get(1)] + "  C) " + q[ordine.get(2)], Testo.AZZURRO));
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("abbandona", NamedTextColor.RED)), c -> p.closeInventory());
        m.apri(p);
    }

    private void guida(Player p) {
        Tipo tipo = plugin.veicoli.tipo(plugin.getConfig().getString("patente.auto-esame", ""));
        if (tipo == null) {
            tipo = plugin.veicoli.tipi().stream().filter(t -> !t.moto() && t.kmh() > 0)
                    .min(Comparator.comparingDouble(Tipo::prezzo)).orElse(null);
        }
        if (tipo == null) return;
        Veicolo auto = plugin.veicoli.immatricola(tipo.id(), p.getUniqueId(), "scuola guida", 0, "scuola");
        if (auto == null || !plugin.veicoli.piazza(auto, p)) {
            if (auto != null) plugin.veicoli.elimina(auto);
            plugin.base.banca().versa(p.getUniqueId(), costo());
            p.sendMessage(Testo.msg("non c'e' spazio per l'auto: soldi restituiti, riprova all'aperto", Testo.ROSSO));
            return;
        }
        esami.put(p.getUniqueId(), new Esame(auto, percorso()));
        ricorda();
        p.sendMessage(Testo.msg("sali e segui i coni, massimo " + limite() + " km/h, 3 errori e sei bocciato", Testo.AZZURRO));
    }

    private int limite() {
        return plugin.getConfig().getInt("patente.limite", 60);
    }

    private void ricorda() {
        plugin.dati.set("auto-esame", esami.values().stream().map(e -> e.auto.id().toString()).toList());
        plugin.salva();
    }

    private void finisci(UUID u, boolean promosso, String perche) {
        Esame e = esami.remove(u);
        if (e == null) return;
        plugin.veicoli.elimina(e.auto);
        ricorda();
        if (promosso) {
            plugin.dati.set("patenti." + u, System.currentTimeMillis());
            plugin.salva();
        }
        Player p = plugin.getServer().getPlayer(u);
        if (p == null) return;
        Riquadri.togli(p, Riquadri.Posto.ALTO_DESTRA);
        p.sendMessage(Testo.msg(promosso ? "promosso! hai la patente" : "bocciato: " + perche, promosso ? Testo.VERDE : Testo.ROSSO));
        p.playSound(p.getLocation(), promosso ? Sound.UI_TOAST_CHALLENGE_COMPLETE : Sound.ENTITY_VILLAGER_NO, 0.9f, 1f);
    }

    void chiudi() {
        for (UUID u : List.copyOf(esami.keySet())) finisci(u, false, "esame interrotto");
    }

    void giro() {
        rischi();
        long ora = System.currentTimeMillis();
        for (Map.Entry<UUID, Esame> x : List.copyOf(esami.entrySet())) {
            Player p = plugin.getServer().getPlayer(x.getKey());
            Esame e = x.getValue();
            if (p == null || ora > e.fine) {
                finisci(x.getKey(), false, "tempo scaduto");
                continue;
            }
            boolean alVolante = p.equals(e.auto.guidatore());
            Location meta = e.giro.get(e.punto);
            if (alVolante) {
                e.sceso = 0;
                String errore = e.auto.kmh() > limite() + 3 ? "troppo veloce" : e.auto.salute() < e.salute - 0.5 ? "hai urtato" : null;
                e.salute = e.auto.salute();
                if (errore != null && ora > e.pausa) {
                    e.pausa = ora + 3000;
                    e.errori++;
                    p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_BASS, 1f, 0.6f);
                    p.sendMessage(Testo.msg("errore: " + errore, Testo.ROSSO));
                    if (e.errori >= 3) {
                        finisci(x.getKey(), false, "troppi errori");
                        continue;
                    }
                }
                Location qui = e.auto.posizioneMondo();
                if (qui != null && qui.getWorld().equals(meta.getWorld()) && qui.distanceSquared(meta) < 16) {
                    p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.4f);
                    if (++e.punto >= e.giro.size()) {
                        finisci(x.getKey(), true, "");
                        continue;
                    }
                    meta = e.giro.get(e.punto);
                }
                p.spawnParticle(Particle.END_ROD, meta.clone().add(0, 2.5, 0), 6, 0.1, 0.8, 0.1, 0);
            } else if (e.sceso == 0) {
                e.sceso = ora;
            } else if (ora - e.sceso > 30_000) {
                finisci(x.getKey(), false, "sei sceso dall'auto");
                continue;
            }
            long s = (e.fine - ora) / 1000;
            Riquadri.mostra(p, Riquadri.Posto.ALTO_DESTRA, 1200,
                    Riquadri.riga(Riquadri.Icona.PATENTE, "ESAME " + s / 60 + ":" + String.format("%02d", s % 60), Riquadri.Tinta.GIALLO),
                    Riquadri.riga(Riquadri.Icona.PATENTE, "CONO " + (e.punto + 1) + "/" + e.giro.size() + "  " + Math.round(e.auto.kmh()) + " KM/H",
                            e.auto.kmh() > limite() ? Riquadri.Tinta.ROSSO : Riquadri.Tinta.BIANCO),
                    Riquadri.riga(Riquadri.Icona.PATENTE, Esposti.verso(p.getLocation(), meta), Riquadri.Tinta.AZZURRO),
                    Riquadri.riga(Riquadri.Icona.PATENTE, "ERRORI " + e.errori + "/3", e.errori == 0 ? Riquadri.Tinta.VERDE : Riquadri.Tinta.ARANCIO));
        }
    }

    void mostra(Player p, String[] a) {
        Player t = a.length == 1 ? plugin.getServer().getPlayerExact(a[0]) : p;
        if (t == null) return;
        boolean si = patente(t.getUniqueId());
        p.sendMessage(Testo.msg((t.equals(p) ? "la tua patente: " : t.getName() + ", patente: ") + (si ? "valida" : "nessuna"),
                si ? Testo.VERDE : Testo.ROSSO));
    }

    private final Map<UUID, UUID> avvisati = new HashMap<>();
    private final Map<UUID, Long> sbandata = new HashMap<>(), investiti = new HashMap<>();

    /** Chi deve avere la patente per il mezzo che sta guidando e non ce l'ha. */
    boolean abusivo(Player p, Veicolo v) {
        return plugin.getConfig().getBoolean("patente.obbligatoria", true) && !patente(p.getUniqueId())
                && !esami.containsKey(p.getUniqueId()) && plugin.cePunto("istruttore")
                && !v.tipo().modo().equals("bici") && !"Noleggio Scirocca".equals(v.venditore());
    }

    /** Senza patente si guida lo stesso, ma l'auto sbanda e si possono travolgere le persone. */
    private void rischi() {
        long ora = System.currentTimeMillis();
        var caso = java.util.concurrent.ThreadLocalRandom.current();
        for (Player p : plugin.getServer().getOnlinePlayers()) {
            Veicolo v = p.getVehicle() == null ? null : plugin.veicoli.daEntita(p.getVehicle());
            if (v == null || !p.equals(v.guidatore()) || !abusivo(p, v)) continue;
            Riquadri.mostra(p, Riquadri.Posto.ALTO_SINISTRA, 1200,
                    Riquadri.riga(Riquadri.Icona.PATENTE, "SENZA PATENTE", Riquadri.Tinta.ROSSO),
                    Riquadri.riga(Riquadri.Icona.PATENTE, "OCCHIO ALLE FORZE DELL'ORDINE", Riquadri.Tinta.GIALLO));
            if (!v.id().equals(avvisati.put(p.getUniqueId(), v.id()))) {
                p.sendMessage(Testo.msg("non hai la patente: rischi multa, sequestro e di fare male a qualcuno", Testo.ROSSO));
            }
            double kmh = v.kmh();
            if (kmh > 30 && sbandata.getOrDefault(p.getUniqueId(), 0L) < ora) {
                sbandata.put(p.getUniqueId(), ora + 3000 + caso.nextInt(3000));
                v.sbanda((caso.nextBoolean() ? 1 : -1) * (5 + Math.min(10, kmh / 12)));
                p.playSound(p.getLocation(), Sound.BLOCK_SAND_BREAK, 1f, 0.6f);
            }
            Location qui = v.posizioneMondo();
            if (kmh <= 15 || qui == null) continue;
            double raggio = v.tipo().larghezza() / 2 + 0.9;
            for (Player altro : qui.getWorld().getNearbyPlayers(qui, raggio)) {
                if (altro.equals(p) || altro.getVehicle() != null || investiti.getOrDefault(altro.getUniqueId(), 0L) > ora) continue;
                investiti.put(altro.getUniqueId(), ora + 2000);
                altro.damage(Math.min(14, kmh / 8), p);
                altro.setVelocity(altro.getLocation().toVector().subtract(qui.toVector()).setY(0.001).normalize()
                        .multiply(0.7).setY(0.4));
                p.sendMessage(Testo.msg("hai investito " + altro.getName() + "!", Testo.ROSSO));
                altro.sendMessage(Testo.msg("ti ha investito " + p.getName() + " (targa " + v.targa() + ")", Testo.ROSSO));
            }
        }
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        finisci(e.getPlayer().getUniqueId(), false, "sei uscito");
    }
}
