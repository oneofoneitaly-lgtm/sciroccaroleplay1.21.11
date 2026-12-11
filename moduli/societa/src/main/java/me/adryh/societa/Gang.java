package me.adryh.societa;

import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Riquadri;
import me.adryh.base.Scelte;
import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.text.format.TextColor;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.OfflinePlayer;
import org.bukkit.Sound;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.entity.Projectile;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.EntityDamageByEntityEvent;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Le quattro gang ufficiali: gradi, patti tra gang, territori.
 * In gang.yml: membri.uuid = {gang, grado, nome}, patti = ["cobra|lupi", ...].
 */
final class Gang implements Listener {
    private static final List<String> UFFICIALI = List.of("scorpioni", "lupi", "cobra", "corvi");
    private static final List<String> GRADI = List.of("recluta", "soldato", "vice", "boss");
    private static final int VICE = 2, BOSS = 3;
    private static final int RAGGIO = 10, PER_CONQUISTARE = 60;

    private record Invito(String gang, long scade) {}

    private final SocietaPlugin plugin;
    private final YamlConfiguration dati;
    private final Map<UUID, Invito> inviti = new HashMap<>();
    /** gang che ha proposto|gang che deve accettare -> scadenza. */
    private final Map<String, Long> proposte = new HashMap<>();
    /** territorio -> gang che lo sta prendendo e da quanti secondi. */
    private final Map<String, String> chi = new HashMap<>();
    private final Map<String, Integer> quanto = new HashMap<>();
    private int secondi;

    Gang(SocietaPlugin plugin) {
        this.plugin = plugin;
        dati = plugin.leggi("gang.yml");
    }

    private void salva() {
        plugin.scrivi(dati, "gang.yml");
    }

    // ------------------------------------------------------------------ dati

    private String nome(String gang) {
        return plugin.getConfig().getString("gang.nomi." + gang, Character.toUpperCase(gang.charAt(0)) + gang.substring(1));
    }

    private TextColor colore(String gang) {
        return TextColor.color(switch (gang) {
            case "scorpioni" -> 0xDEAA22;
            case "lupi" -> 0x6E9BE8;
            case "cobra" -> 0x56C06A;
            default -> 0xB478E8;
        });
    }

    /** La gang dal nome scritto in un comando, null se non esiste. */
    private String trova(String testo) {
        return UFFICIALI.stream().filter(g -> g.equalsIgnoreCase(testo) || nome(g).equalsIgnoreCase(testo)).findFirst().orElse(null);
    }

    private String gang(UUID u) {
        String g = dati.getString("membri." + u + ".gang");
        return g != null && UFFICIALI.contains(g) ? g : null;
    }

    private int grado(UUID u) {
        return dati.getInt("membri." + u + ".grado");
    }

    private List<UUID> membri(String gang) {
        ConfigurationSection s = dati.getConfigurationSection("membri");
        if (s == null) return List.of();
        return s.getKeys(false).stream().filter(k -> gang.equals(s.getString(k + ".gang"))).map(UUID::fromString)
                .sorted(Comparator.comparingInt((UUID u) -> -grado(u))).toList();
    }

    private String chiamato(UUID u) {
        return dati.getString("membri." + u + ".nome", "?");
    }

    private List<Player> online(String gang) {
        List<Player> out = new ArrayList<>();
        for (UUID u : membri(gang)) {
            Player p = plugin.getServer().getPlayer(u);
            if (p != null) out.add(p);
        }
        return out;
    }

    private void avvisa(String gang, String testo) {
        online(gang).forEach(p -> p.sendMessage(Testo.msg(testo, colore(gang))));
    }

    private static String coppia(String a, String b) {
        return a.compareTo(b) < 0 ? a + "|" + b : b + "|" + a;
    }

    private boolean alleate(String a, String b) {
        return a != null && b != null && (a.equals(b) || dati.getStringList("patti").contains(coppia(a, b)));
    }

    private boolean admin(Player p) {
        return p.hasPermission("scirocca.admin");
    }

    private void metti(UUID u, String nome, String gang, int grado) {
        dati.set("membri." + u + ".gang", gang);
        dati.set("membri." + u + ".grado", grado);
        dati.set("membri." + u + ".nome", nome);
        salva();
    }

    private void togli(UUID u) {
        dati.set("membri." + u, null);
        salva();
    }

    /** Un solo boss: chi lo era diventa vice. */
    private void faiBoss(UUID u, String nome, String gang) {
        for (UUID altro : membri(gang)) {
            if (!altro.equals(u) && grado(altro) == BOSS) dati.set("membri." + altro + ".grado", VICE);
        }
        metti(u, nome, gang, BOSS);
        avvisa(gang, nome + " e' il nuovo boss");
    }

    // ------------------------------------------------------------------ chi puo' cosa

    private boolean comanda(Player p, UUID su) {
        if (admin(p)) return true;
        String mia = gang(p.getUniqueId());
        return mia != null && mia.equals(gang(su)) && grado(p.getUniqueId()) >= VICE && grado(p.getUniqueId()) > grado(su);
    }

    private void promuovi(Player p, UUID u, int di) {
        String g = gang(u);
        if (g == null || !comanda(p, u)) {
            p.sendMessage(Testo.msg("non puoi", Testo.ROSSO));
            return;
        }
        int nuovo = grado(u) + di;
        // si da' al massimo un grado sotto il proprio; il boss lo nomina lo staff o /gang boss
        int tetto = admin(p) ? VICE : Math.min(VICE, grado(p.getUniqueId()) - 1);
        if (nuovo < 0 || di > 0 && nuovo > tetto) {
            p.sendMessage(Testo.msg(di > 0 ? "non puoi salire oltre (per il boss: /gang boss)" : "e' gia' al grado minimo", Testo.ROSSO));
            return;
        }
        dati.set("membri." + u + ".grado", nuovo);
        salva();
        avvisa(g, chiamato(u) + " ora e' " + GRADI.get(nuovo));
        if (!g.equals(gang(p.getUniqueId()))) p.sendMessage(Testo.msg(chiamato(u) + " ora e' " + GRADI.get(nuovo), Testo.VERDE));
    }

    private void rimuovi(Player p, UUID u) {
        String g = gang(u);
        if (g == null || !comanda(p, u)) {
            p.sendMessage(Testo.msg("non puoi", Testo.ROSSO));
            return;
        }
        String nome = chiamato(u);
        togli(u);
        avvisa(g, nome + " e' stato cacciato dalla gang");
        Player t = plugin.getServer().getPlayer(u);
        if (t != null) t.sendMessage(Testo.msg("sei fuori dalla gang " + nome(g), Testo.ROSSO));
        if (!g.equals(gang(p.getUniqueId()))) p.sendMessage(Testo.msg(nome + " rimosso", Testo.VERDE));
    }

    private void aggiungi(Player p, String[] a) {
        Player t = a.length >= 2 ? plugin.getServer().getPlayerExact(a[1]) : null;
        if (t == null) {
            p.sendMessage(Testo.msg("/gang aggiungi <giocatore online>" + (admin(p) ? " [gang]" : ""), Testo.GRIGIO));
            return;
        }
        if (gang(t.getUniqueId()) != null) {
            p.sendMessage(Testo.msg(t.getName() + " e' gia' in una gang", Testo.ROSSO));
            return;
        }
        // lo staff mette direttamente
        if (admin(p) && a.length >= 3) {
            String g = trova(a[2]);
            if (g == null) {
                p.sendMessage(Testo.msg("gang: " + String.join(", ", UFFICIALI), Testo.ROSSO));
                return;
            }
            metti(t.getUniqueId(), t.getName(), g, 0);
            avvisa(g, t.getName() + " e' entrato nella gang");
            p.sendMessage(Testo.msg(t.getName() + " aggiunto ai " + nome(g), Testo.VERDE));
            return;
        }
        String mia = gang(p.getUniqueId());
        if (mia == null || grado(p.getUniqueId()) < VICE) {
            p.sendMessage(Testo.msg("solo boss e vice possono aggiungere", Testo.ROSSO));
            return;
        }
        inviti.put(t.getUniqueId(), new Invito(mia, System.currentTimeMillis() + 60_000));
        t.sendMessage(Testo.msg(p.getName() + " ti vuole nei " + nome(mia) + "  ", colore(mia))
                .append(Testo.t("[accetta]", Testo.VERDE).clickEvent(ClickEvent.runCommand("/gang accetta"))));
        p.sendMessage(Testo.msg("invito mandato a " + t.getName(), Testo.VERDE));
    }

    private void patto(Player p, String sub, String altra) {
        String mia = gang(p.getUniqueId()), g = altra == null ? null : trova(altra);
        if (mia == null || grado(p.getUniqueId()) != BOSS) {
            p.sendMessage(Testo.msg("i patti li fa il boss", Testo.ROSSO));
            return;
        }
        if (g == null || g.equals(mia)) {
            p.sendMessage(Testo.msg("/gang " + sub + " <altra gang>", Testo.GRIGIO));
            return;
        }
        List<String> patti = dati.getStringList("patti");
        if (sub.equals("rompi")) {
            if (!patti.remove(coppia(mia, g))) {
                p.sendMessage(Testo.msg("non c'e' un patto con i " + nome(g), Testo.ROSSO));
                return;
            }
            dati.set("patti", patti);
            salva();
            plugin.getServer().sendMessage(Testo.msg("i " + nome(mia) + " hanno rotto il patto con i " + nome(g), Testo.ROSSO));
            return;
        }
        if (alleate(mia, g)) {
            p.sendMessage(Testo.msg("siete gia' alleati", Testo.GRIGIO));
            return;
        }
        // se loro l'avevano gia' proposto, questo e' il si'
        Long scade = proposte.remove(g + "|" + mia);
        if (scade != null && scade > System.currentTimeMillis()) {
            patti.add(coppia(mia, g));
            dati.set("patti", patti);
            salva();
            plugin.getServer().sendMessage(Testo.msg("patto tra " + nome(mia) + " e " + nome(g) + "!", Testo.ORO));
            return;
        }
        Player boss = online(g).stream().filter(o -> grado(o.getUniqueId()) == BOSS).findFirst().orElse(null);
        if (boss == null) {
            p.sendMessage(Testo.msg("il boss dei " + nome(g) + " non e' online", Testo.ROSSO));
            return;
        }
        proposte.put(mia + "|" + g, System.currentTimeMillis() + 120_000);
        boss.sendMessage(Testo.msg("i " + nome(mia) + " vi propongono un patto  ", colore(mia))
                .append(Testo.t("[accetta]", Testo.VERDE).clickEvent(ClickEvent.runCommand("/gang patto " + mia))));
        p.sendMessage(Testo.msg("proposta mandata", Testo.VERDE));
    }

    // ------------------------------------------------------------------ comandi

    void comando(Player p, String[] a) {
        String sub = a.length > 0 ? a[0].toLowerCase() : "";
        UUID u = p.getUniqueId();
        String mia = gang(u);
        switch (sub) {
            case "" -> menu(p);
            case "aggiungi", "invita" -> aggiungi(p, a);
            case "accetta" -> {
                Invito i = inviti.remove(u);
                if (i == null || i.scade() < System.currentTimeMillis() || mia != null) {
                    p.sendMessage(Testo.msg("nessun invito", Testo.ROSSO));
                    return;
                }
                metti(u, p.getName(), i.gang(), 0);
                avvisa(i.gang(), p.getName() + " e' entrato nella gang");
            }
            case "promuovi", "retrocedi", "rimuovi", "caccia" -> {
                UUID t = a.length == 2 ? cerca(a[1]) : null;
                if (t == null) p.sendMessage(Testo.msg("/gang " + sub + " <membro>", Testo.GRIGIO));
                else if (sub.equals("promuovi")) promuovi(p, t, 1);
                else if (sub.equals("retrocedi")) promuovi(p, t, -1);
                else rimuovi(p, t);
            }
            case "boss" -> {
                Player t = a.length >= 2 ? plugin.getServer().getPlayerExact(a[1]) : null;
                String g = t == null ? null : a.length >= 3 ? trova(a[2]) : gang(t.getUniqueId());
                boolean mioPassaggio = t != null && mia != null && grado(u) == BOSS && mia.equals(gang(t.getUniqueId())) && mia.equals(g);
                if (t == null || g == null) p.sendMessage(Testo.msg("/gang boss <giocatore> <gang>", Testo.GRIGIO));
                else if (!admin(p) && !mioPassaggio) p.sendMessage(Testo.msg("il boss lo nomina lo staff", Testo.ROSSO));
                else faiBoss(t.getUniqueId(), t.getName(), g);
            }
            case "esci" -> {
                if (mia == null) {
                    p.sendMessage(Testo.msg("non sei in una gang", Testo.ROSSO));
                    return;
                }
                togli(u);
                p.sendMessage(Testo.msg("hai lasciato i " + nome(mia), Testo.ORO));
                avvisa(mia, p.getName() + " ha lasciato la gang");
            }
            case "patto", "rompi" -> patto(p, sub, a.length == 2 ? a[1] : null);
            case "lista" -> lista(p);
            case "territorio" -> {
                if (!admin(p)) return;
                if (a.length < 2) p.sendMessage(Testo.msg("/gang territorio <nome>", Testo.GRIGIO));
                else plugin.piazza(p, "territorio", Map.of("nome", String.join(" ", List.of(a).subList(1, a.length)), "banda", ""));
            }
            case "togli" -> {
                if (admin(p)) plugin.togli(p, "territorio");
            }
            default -> p.sendMessage(Testo.msg("/gang [aggiungi|accetta|promuovi|retrocedi|rimuovi|esci|patto|rompi|lista"
                    + (admin(p) ? "|boss|territorio|togli" : "") + "]", Testo.GRIGIO));
        }
    }

    /** Un membro (anche offline) per nome. */
    private UUID cerca(String nome) {
        for (String g : UFFICIALI) {
            for (UUID u : membri(g)) if (chiamato(u).equalsIgnoreCase(nome)) return u;
        }
        return null;
    }

    private void lista(Player p) {
        for (String g : UFFICIALI) p.sendMessage(Testo.msg(nome(g) + ": " + riassunto(g), colore(g)));
    }

    private String riassunto(String g) {
        String boss = membri(g).stream().filter(u -> grado(u) == BOSS).map(this::chiamato).findFirst().orElse("nessuno");
        String patti = String.join(", ", UFFICIALI.stream().filter(o -> !o.equals(g) && alleate(g, o)).map(this::nome).toList());
        return "boss " + boss + ", " + membri(g).size() + " membri, " + territori().stream()
                .filter(id -> g.equals(plugin.punti.dati(id).getString("banda"))).count() + " territori"
                + (patti.isEmpty() ? "" : ", patto con " + patti);
    }

    // ------------------------------------------------------------------ menu

    private Component titolo(String g) {
        return Testo.t(nome(g), colore(g));
    }

    private void chiudi(Menu m, Player p, String casella, Runnable indietro) {
        m.metti(m.casella(casella), Oggetti.icona(indietro == null ? "btn_x" : "btn_indietro",
                Testo.t(indietro == null ? "chiudi" : "indietro", Testo.ROSSO)), c -> {
            if (indietro == null) p.closeInventory();
            else indietro.run();
        });
    }

    /** Senza gang: le quattro gang. In una gang: i membri e i patti. */
    private void menu(Player p) {
        String g = gang(p.getUniqueId());
        if (g == null) {
            Menu m = new Menu("negozio", "gang");
            List<Integer> posti = m.zona("elenco");
            for (int i = 0; i < UFFICIALI.size(); i++) {
                String o = UFFICIALI.get(i);
                m.metti(posti.get(i * 2), Oggetti.icona("stemma_" + o, titolo(o), Testo.t(riassunto(o), Testo.GRIGIO),
                        Testo.t("si entra su invito di boss o vice", Testo.GRIGIO)));
            }
            chiudi(m, p, "chiudi", null);
            m.apri(p);
            return;
        }
        Menu m = new Menu("elenco28", nome(g));
        List<Integer> posti = m.zona("elenco");
        int n = 0;
        for (UUID u : membri(g)) {
            if (n >= posti.size()) break;
            OfflinePlayer o = plugin.getServer().getOfflinePlayer(u);
            m.metti(posti.get(n++), Oggetti.testa(o, Testo.t(chiamato(u), colore(g)), Testo.t(GRADI.get(grado(u)), Testo.AZZURRO),
                    Testo.t(o.isOnline() ? "online" : "offline", o.isOnline() ? Testo.VERDE : Testo.ROSSO)), c -> scheda(p, u));
        }
        m.metti(m.casella("indietro"), Oggetti.icona("patto", Testo.t("patti", Testo.ORO), Testo.t(riassunto(g), Testo.GRIGIO)),
                c -> patti(p));
        chiudi(m, p, "chiudi", null);
        m.apri(p);
    }

    private void scheda(Player p, UUID u) {
        String g = gang(u);
        if (g == null || !g.equals(gang(p.getUniqueId()))) return;
        Menu m = new Menu("az_scheda", "membro");
        int grado = grado(u);
        boolean puo = comanda(p, u);
        m.metti(m.casella("persona"), Oggetti.testa(plugin.getServer().getOfflinePlayer(u), Testo.t(chiamato(u), colore(g)),
                Testo.t(GRADI.get(grado), Testo.AZZURRO)));
        m.metti(m.casella("promuovi"), Oggetti.icona("az_su", Testo.t("promuovi", Testo.VERDE),
                Testo.t(!puo ? "non puoi" : grado < VICE ? "diventa " + GRADI.get(grado + 1) : "grado massimo", Testo.GRIGIO)), c -> {
            promuovi(p, u, 1);
            scheda(p, u);
        });
        m.metti(m.casella("retrocedi"), Oggetti.icona("az_giu", Testo.t("retrocedi", Testo.ORO),
                Testo.t(!puo ? "non puoi" : grado > 0 ? "diventa " + GRADI.get(grado - 1) : "grado minimo", Testo.GRIGIO)), c -> {
            promuovi(p, u, -1);
            scheda(p, u);
        });
        m.metti(m.casella("licenzia"), Oggetti.icona("az_via", Testo.t("rimuovi", Testo.ROSSO),
                Testo.t(puo ? "esce dalla gang" : "non puoi", Testo.GRIGIO)), c -> {
            if (!comanda(p, u)) return;
            Scelte.conferma(p, "rimuovi", "az_via", Testo.t(chiamato(u), Testo.ROSSO),
                    List.of(Testo.t("vuoi cacciarlo?", Testo.GRIGIO)), "rimuovi", () -> {
                        rimuovi(p, u);
                        menu(p);
                    });
        });
        chiudi(m, p, "indietro", () -> menu(p));
        m.apri(p);
    }

    private void patti(Player p) {
        String mia = gang(p.getUniqueId());
        if (mia == null) return;
        Menu m = new Menu("negozio", "patti");
        List<Integer> posti = m.zona("elenco");
        int n = 0;
        for (String g : UFFICIALI) {
            if (g.equals(mia)) continue;
            boolean alleati = alleate(mia, g);
            m.metti(posti.get(n), Oggetti.icona("stemma_" + g, titolo(g),
                    Testo.t(alleati ? "alleati" : "nessun patto", alleati ? Testo.VERDE : Testo.GRIGIO),
                    Testo.t(grado(p.getUniqueId()) != BOSS ? "decide il boss" : alleati ? "clicca per rompere il patto"
                            : "clicca per proporre o accettare", Testo.GRIGIO)), c -> {
                p.closeInventory();
                patto(p, alleate(mia, g) ? "rompi" : "patto", g);
            });
            n += 2;
        }
        chiudi(m, p, "chiudi", null);
        m.apri(p);
    }

    // ------------------------------------------------------------------ fuoco amico

    @EventHandler(ignoreCancelled = true)
    public void onColpo(EntityDamageByEntityEvent e) {
        if (!(e.getEntity() instanceof Player vittima) || plugin.getConfig().getBoolean("gang.fuoco-amico", false)) return;
        Player autore = e.getDamager() instanceof Player p ? p
                : e.getDamager() instanceof Projectile pr && pr.getShooter() instanceof Player s ? s : null;
        if (autore == null || autore.equals(vittima)) return;
        if (alleate(gang(autore.getUniqueId()), gang(vittima.getUniqueId()))) e.setCancelled(true);
    }

    // ------------------------------------------------------------------ territori

    private List<String> territori() {
        return plugin.punti.tutti().stream()
                .filter(id -> "territorio".equals(plugin.punti.dati(id).getString("tipo"))).toList();
    }

    void giro() {
        secondi++;
        for (String id : territori()) {
            Location l = plugin.punti.dove(id);
            if (l == null) continue;
            ConfigurationSection s = plugin.punti.dati(id);
            String salvata = s.getString("banda", "");
            String padrone = UFFICIALI.contains(salvata) ? salvata : "";
            List<Player> vicini = new ArrayList<>(l.getWorld().getNearbyPlayers(l, RAGGIO));
            Map<String, Integer> presenti = new HashMap<>();
            for (Player p : vicini) {
                String g = gang(p.getUniqueId());
                if (g != null && !p.isDead() && p.getGameMode() != GameMode.SPECTATOR) presenti.merge(g, 1, Integer::sum);
            }
            // gli alleati del padrone non attaccano; attaccano solo gang tutte dalla stessa parte
            List<String> contro = presenti.keySet().stream().filter(g -> padrone.isEmpty() || !alleate(g, padrone)).toList();
            boolean difeso = presenti.keySet().stream().anyMatch(g -> !padrone.isEmpty() && alleate(g, padrone));
            boolean insieme = !contro.isEmpty() && contro.stream().allMatch(x -> contro.stream().allMatch(y -> alleate(x, y)));
            if (insieme && !difeso) {
                String attacca = contro.contains(chi.get(id)) ? chi.get(id)
                        : contro.stream().max(Comparator.comparingInt(presenti::get)).orElseThrow();
                if (!attacca.equals(chi.get(id))) quanto.put(id, 0);
                chi.put(id, attacca);
                int n = quanto.merge(id, 1, Integer::sum);
                if (n == 1 && !padrone.isEmpty()) avvisa(padrone, "attaccano il territorio " + s.getString("nome") + "!");
                if (n >= PER_CONQUISTARE) {
                    quanto.remove(id);
                    chi.remove(id);
                    s.set("banda", attacca);
                    plugin.punti.rinfresca(id);
                    plugin.getServer().sendMessage(Testo.msg("i " + nome(attacca) + " hanno preso " + s.getString("nome"), colore(attacca)));
                    vicini.forEach(p -> p.playSound(p.getLocation(), Sound.EVENT_RAID_HORN, 20f, 1f));
                }
            } else if (contro.isEmpty()) {
                quanto.computeIfPresent(id, (k, v) -> v <= 1 ? null : v - 1);
            }
            int n = quanto.getOrDefault(id, 0);
            for (Player p : vicini) {
                var riga1 = Riquadri.riga(Riquadri.Icona.BANDIERA, "TERRITORIO " + s.getString("nome"), Riquadri.Tinta.BIANCO);
                var riga2 = Riquadri.riga(Riquadri.Icona.BANDIERA, padrone.isEmpty() ? "LIBERO" : "DEI " + nome(padrone),
                        padrone.isEmpty() ? Riquadri.Tinta.GRIGIO : alleate(gang(p.getUniqueId()), padrone) ? Riquadri.Tinta.VERDE
                                : Riquadri.Tinta.ROSSO);
                if (n > 0) {
                    Riquadri.mostra(p, Riquadri.Posto.ALTO_SINISTRA, 2200, riga1, riga2, Riquadri.riga(Riquadri.Icona.BANDIERA,
                            "CONQUISTA " + n * 100 / PER_CONQUISTARE + "%", Riquadri.Tinta.GIALLO));
                } else {
                    Riquadri.mostra(p, Riquadri.Posto.ALTO_SINISTRA, 2200, riga1, riga2);
                }
            }
        }
        if (secondi % (60 * Math.max(1, plugin.getConfig().getInt("gang.rendita-minuti", 10))) == 0) rendita();
    }

    private void rendita() {
        double totale = plugin.getConfig().getDouble("gang.rendita", 150);
        for (String id : territori()) {
            String g = plugin.punti.dati(id).getString("banda", "");
            if (!UFFICIALI.contains(g)) continue;
            List<Player> membri = online(g);
            for (Player p : membri) {
                double parte = Math.floor(totale / membri.size());
                plugin.base.banca().versa(p.getUniqueId(), parte);
                p.sendMessage(Testo.msg("rendita di " + plugin.punti.dati(id).getString("nome") + ": +" + Testo.euro(parte), Testo.VERDE));
            }
        }
    }
}
