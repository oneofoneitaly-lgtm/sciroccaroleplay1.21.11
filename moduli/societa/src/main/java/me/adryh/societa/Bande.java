package me.adryh.societa;

import me.adryh.base.Riquadri;
import me.adryh.base.Testo;
import net.kyori.adventure.text.event.ClickEvent;
import org.bukkit.Location;
import org.bukkit.Sound;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/** Le bande: si conquista un territorio restando alla bandiera, e il territorio rende. */
final class Bande {
    private static final int RAGGIO = 10, PER_CONQUISTARE = 60;

    private final SocietaPlugin plugin;
    private final YamlConfiguration dati;
    /** territorio -> banda che lo sta prendendo e da quanti secondi. */
    private final Map<String, String> chi = new HashMap<>();
    private final Map<String, Integer> quanto = new HashMap<>();
    private final Map<UUID, String> inviti = new HashMap<>();
    private int secondi;

    Bande(SocietaPlugin plugin) {
        this.plugin = plugin;
        dati = plugin.leggi("bande.yml");
    }

    private void salva() {
        plugin.scrivi(dati, "bande.yml");
    }

    private String banda(UUID u) {
        for (String nome : dati.getKeys(false)) {
            if (dati.getStringList(nome + ".membri").contains(u.toString())) return nome;
        }
        return null;
    }

    private boolean capo(Player p, String banda) {
        return p.getUniqueId().toString().equals(dati.getString(banda + ".capo"));
    }

    void comando(Player p, String[] a) {
        String sub = a.length > 0 ? a[0].toLowerCase() : "";
        String mia = banda(p.getUniqueId());
        switch (sub) {
            case "crea" -> {
                double costo = plugin.getConfig().getDouble("bande.costo", 2000);
                if (mia != null) p.sendMessage(Testo.msg("sei gia' nella banda " + mia, Testo.ROSSO));
                else if (a.length != 2 || !a[1].matches("[A-Za-z0-9_]{3,14}")) {
                    p.sendMessage(Testo.msg("/banda crea <nome> (3-14 lettere)", Testo.GRIGIO));
                } else if (dati.getKeys(false).stream().anyMatch(a[1]::equalsIgnoreCase)) {
                    p.sendMessage(Testo.msg("nome gia' usato", Testo.ROSSO));
                } else if (!plugin.base.banca().preleva(p.getUniqueId(), costo)) {
                    p.sendMessage(Testo.msg("servono " + Testo.euro(costo), Testo.ROSSO));
                } else {
                    dati.set(a[1] + ".capo", p.getUniqueId().toString());
                    dati.set(a[1] + ".membri", new ArrayList<>(List.of(p.getUniqueId().toString())));
                    salva();
                    p.sendMessage(Testo.msg("hai fondato la banda " + a[1], Testo.VERDE));
                }
            }
            case "invita" -> {
                Player t = a.length == 2 ? plugin.getServer().getPlayerExact(a[1]) : null;
                if (mia == null || !capo(p, mia)) p.sendMessage(Testo.msg("solo il capo puo' invitare", Testo.ROSSO));
                else if (t == null || banda(t.getUniqueId()) != null) p.sendMessage(Testo.msg("giocatore non valido", Testo.ROSSO));
                else {
                    inviti.put(t.getUniqueId(), mia);
                    t.sendMessage(Testo.msg(p.getName() + " ti invita nella banda " + mia + "  ", Testo.ORO)
                            .append(Testo.t("[accetta]", Testo.VERDE).clickEvent(ClickEvent.runCommand("/banda accetta"))));
                    p.sendMessage(Testo.msg("invito mandato", Testo.VERDE));
                }
            }
            case "accetta" -> {
                String nome = inviti.remove(p.getUniqueId());
                if (nome == null || mia != null || !dati.isConfigurationSection(nome)) {
                    p.sendMessage(Testo.msg("nessun invito", Testo.ROSSO));
                    return;
                }
                List<String> membri = dati.getStringList(nome + ".membri");
                membri.add(p.getUniqueId().toString());
                dati.set(nome + ".membri", membri);
                salva();
                avvisa(nome, p.getName() + " e' entrato nella banda");
            }
            case "esci", "caccia" -> {
                Player t = sub.equals("esci") ? p : a.length == 2 ? plugin.getServer().getPlayerExact(a[1]) : null;
                if (mia == null || t == null || !mia.equals(banda(t.getUniqueId())) || sub.equals("caccia") && !capo(p, mia)) {
                    p.sendMessage(Testo.msg("non puoi", Testo.ROSSO));
                } else if (capo(t, mia)) {
                    sciogli(mia);
                } else {
                    List<String> membri = dati.getStringList(mia + ".membri");
                    membri.remove(t.getUniqueId().toString());
                    dati.set(mia + ".membri", membri);
                    salva();
                    t.sendMessage(Testo.msg("non sei piu' nella banda " + mia, Testo.ORO));
                    avvisa(mia, t.getName() + " ha lasciato la banda");
                }
            }
            case "info", "lista" -> {
                if (dati.getKeys(false).isEmpty()) p.sendMessage(Testo.msg("non ci sono bande", Testo.GRIGIO));
                for (String nome : dati.getKeys(false)) {
                    long terre = territori().stream().filter(id -> nome.equals(plugin.punti.dati(id).getString("banda"))).count();
                    p.sendMessage(Testo.msg(nome + (nome.equals(mia) ? " (la tua)" : "") + ": "
                            + dati.getStringList(nome + ".membri").size() + " membri, " + terre + " territori", Testo.AZZURRO));
                }
            }
            case "territorio" -> {
                if (!p.hasPermission("scirocca.admin")) return;
                if (a.length < 2) p.sendMessage(Testo.msg("/banda territorio <nome>", Testo.GRIGIO));
                else plugin.piazza(p, "territorio", Map.of("nome", String.join(" ", List.of(a).subList(1, a.length)), "banda", ""));
            }
            case "togli" -> {
                if (p.hasPermission("scirocca.admin")) plugin.togli(p, "territorio");
            }
            default -> p.sendMessage(Testo.msg("/banda crea|invita|accetta|esci|caccia|lista", Testo.GRIGIO));
        }
    }

    private void sciogli(String nome) {
        avvisa(nome, "la banda e' stata sciolta");
        dati.set(nome, null);
        salva();
        for (String id : territori()) {
            ConfigurationSection s = plugin.punti.dati(id);
            if (nome.equals(s.getString("banda"))) {
                s.set("banda", "");
                plugin.punti.rinfresca(id);
            }
        }
    }

    private List<Player> online(String banda) {
        List<Player> out = new ArrayList<>();
        for (String u : dati.getStringList(banda + ".membri")) {
            Player p = plugin.getServer().getPlayer(UUID.fromString(u));
            if (p != null) out.add(p);
        }
        return out;
    }

    private void avvisa(String banda, String testo) {
        online(banda).forEach(p -> p.sendMessage(Testo.msg(testo, Testo.ORO)));
    }

    private List<String> territori() {
        return plugin.punti.tutti().stream()
                .filter(id -> "territorio".equals(plugin.punti.dati(id).getString("tipo"))).toList();
    }

    void giro() {
        secondi++;
        Set<UUID> dentro = new HashSet<>();
        for (String id : territori()) {
            Location l = plugin.punti.dove(id);
            if (l == null) continue;
            ConfigurationSection s = plugin.punti.dati(id);
            String padrone = s.getString("banda", "");
            List<Player> vicini = new ArrayList<>(l.getWorld().getNearbyPlayers(l, RAGGIO));
            Set<String> presenti = new HashSet<>();
            for (Player p : vicini) {
                String b = banda(p.getUniqueId());
                if (b != null && !p.isDead() && p.getGameMode() != org.bukkit.GameMode.SPECTATOR) presenti.add(b);
            }
            String attacca = presenti.size() == 1 ? presenti.iterator().next() : null;
            if (attacca != null && !attacca.equals(padrone)) {
                if (!attacca.equals(chi.get(id))) quanto.put(id, 0);
                chi.put(id, attacca);
                int n = quanto.merge(id, 1, Integer::sum);
                if (n == 1 && !padrone.isEmpty()) avvisa(padrone, "attaccano il territorio " + s.getString("nome") + "!");
                if (n >= PER_CONQUISTARE) {
                    quanto.remove(id);
                    chi.remove(id);
                    s.set("banda", attacca);
                    plugin.punti.rinfresca(id);
                    plugin.getServer().sendMessage(Testo.msg("la banda " + attacca + " ha preso " + s.getString("nome"), Testo.ROSSO));
                    vicini.forEach(p -> p.playSound(p.getLocation(), Sound.EVENT_RAID_HORN, 20f, 1f));
                    padrone = attacca;
                }
            } else if (presenti.isEmpty() || presenti.contains(padrone) && presenti.size() == 1) {
                quanto.computeIfPresent(id, (k, v) -> v <= 1 ? null : v - 1);
            }
            for (Player p : vicini) {
                dentro.add(p.getUniqueId());
                int n = quanto.getOrDefault(id, 0);
                var riga1 = Riquadri.riga(Riquadri.Icona.BANDIERA, "TERRITORIO " + s.getString("nome"), Riquadri.Tinta.BIANCO);
                var riga2 = Riquadri.riga(Riquadri.Icona.BANDIERA, padrone.isEmpty() ? "LIBERO" : "DI " + padrone,
                        padrone.isEmpty() ? Riquadri.Tinta.GRIGIO : Riquadri.Tinta.ROSSO);
                if (n > 0) {
                    Riquadri.mostra(p, Riquadri.Posto.ALTO_SINISTRA, 2200, riga1, riga2, Riquadri.riga(Riquadri.Icona.BANDIERA,
                            "CONQUISTA " + n * 100 / PER_CONQUISTARE + "%", Riquadri.Tinta.GIALLO));
                } else {
                    Riquadri.mostra(p, Riquadri.Posto.ALTO_SINISTRA, 2200, riga1, riga2);
                }
            }
        }
        if (secondi % (60 * Math.max(1, plugin.getConfig().getInt("bande.rendita-minuti", 10))) == 0) rendita();
    }

    private void rendita() {
        double quanto = plugin.getConfig().getDouble("bande.rendita", 150);
        for (String id : territori()) {
            String b = plugin.punti.dati(id).getString("banda", "");
            if (b.isEmpty()) continue;
            List<Player> membri = online(b);
            for (Player p : membri) {
                double parte = Math.floor(quanto / membri.size());
                plugin.base.banca().versa(p.getUniqueId(), parte);
                p.sendMessage(Testo.msg("rendita di " + plugin.punti.dati(id).getString("nome") + ": +" + Testo.euro(parte), Testo.VERDE));
            }
        }
    }
}
