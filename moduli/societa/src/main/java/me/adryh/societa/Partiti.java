package me.adryh.societa;

import me.adryh.base.Scelte;
import me.adryh.base.Testo;
import net.kyori.adventure.text.event.ClickEvent;
import org.bukkit.OfflinePlayer;
import org.bukkit.Sound;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Partiti politici con gradi: simpatizzante, iscritto, dirigente, segretario - @Adryh01 */
final class Partiti {
    static final List<String> GRADI = List.of("Simpatizzante", "Iscritto", "Dirigente", "Segretario");
    private static final List<String> TUTTI = List.of("futuro", "patto", "verdi", "popolare");

    private final SocietaPlugin plugin;
    private final YamlConfiguration dati;
    private final Map<UUID, String[]> inviti = new HashMap<>();

    Partiti(SocietaPlugin plugin) {
        this.plugin = plugin;
        dati = plugin.leggi("partiti.yml");
    }

    private void salva() {
        plugin.scrivi(dati, "partiti.yml");
    }

    String nome(String id) {
        return plugin.getConfig().getString("partiti.nomi." + id, id);
    }

    /** id del partito di una persona, null se non iscritta. */
    String di(UUID u) {
        return dati.getString("membri." + u + ".partito");
    }

    int grado(UUID u) {
        return dati.getInt("membri." + u + ".grado");
    }

    private String chiamato(UUID u) {
        String n = dati.getString("membri." + u + ".nome");
        return n != null ? n : plugin.getServer().getOfflinePlayer(u).getName();
    }

    /** Candidarsi costa meno ai dirigenti e niente al segretario. */
    double sconto(UUID u) {
        if (di(u) == null) return 1;
        return grado(u) >= 3 ? 0 : grado(u) == 2 ? 0.5 : 1;
    }

    private List<UUID> membri(String partito) {
        List<UUID> out = new ArrayList<>();
        ConfigurationSection s = dati.getConfigurationSection("membri");
        if (s == null) return out;
        for (String k : s.getKeys(false)) if (partito.equals(s.getString(k + ".partito"))) out.add(UUID.fromString(k));
        out.sort((x, y) -> grado(y) - grado(x));
        return out;
    }

    private void entra(UUID u, String nome, String partito, int grado) {
        dati.set("membri." + u + ".partito", partito);
        dati.set("membri." + u + ".grado", grado);
        dati.set("membri." + u + ".nome", nome);
        salva();
    }

    private UUID trova(String nome) {
        for (String k : dati.getConfigurationSection("membri") == null ? new ArrayList<String>()
                : new ArrayList<>(dati.getConfigurationSection("membri").getKeys(false))) {
            if (nome.equalsIgnoreCase(dati.getString("membri." + k + ".nome"))) return UUID.fromString(k);
        }
        return null;
    }

    private void avvisa(String partito, String testo) {
        for (UUID u : membri(partito)) {
            Player p = plugin.getServer().getPlayer(u);
            if (p != null) p.sendMessage(Testo.msg(testo, Testo.AZZURRO));
        }
    }

    void comando(Player p, String[] a) {
        UUID io = p.getUniqueId();
        String mio = di(io);
        String sub = a.length > 0 ? a[0].toLowerCase() : "info";
        boolean staff = p.hasPermission("scirocca.admin");
        switch (sub) {
            case "info", "lista" -> {
                if (mio == null || sub.equals("info") && a.length > 1) {
                    p.sendMessage(Testo.msg("i partiti di Scirocca", Testo.ORO));
                    for (String id : TUTTI) p.sendMessage(Testo.t("  " + nome(id) + ": " + membri(id).size() + " iscritti", Testo.GRIGIO));
                    if (mio == null) p.sendMessage(Testo.msg("per iscriverti chiedi a un dirigente del partito", Testo.GRIGIO));
                    return;
                }
                p.sendMessage(Testo.msg(nome(mio) + " - tu sei " + GRADI.get(grado(io)), Testo.ORO));
                for (UUID u : membri(mio)) {
                    p.sendMessage(Testo.t("  " + GRADI.get(grado(u)) + " " + chiamato(u), plugin.getServer().getPlayer(u) != null ? Testo.VERDE : Testo.GRIGIO));
                }
            }
            case "aggiungi" -> {
                Player t = a.length > 1 ? plugin.getServer().getPlayerExact(a[1]) : null;
                if (mio == null || grado(io) < 2) p.sendMessage(Testo.msg("solo dirigenti e segretario iscrivono", Testo.ROSSO));
                else if (t == null || t.equals(p) || !Scelte.vicini(p, t)) p.sendMessage(Testo.msg("/partito aggiungi <giocatore vicino>", Testo.GRIGIO));
                else if (di(t.getUniqueId()) != null) p.sendMessage(Testo.msg("e' gia' iscritto a un partito", Testo.ROSSO));
                else {
                    inviti.put(t.getUniqueId(), new String[]{mio, p.getName()});
                    t.sendMessage(Testo.msg(p.getName() + " ti invita nel partito " + nome(mio) + "  ", Testo.ORO)
                            .append(Testo.t("[iscriviti]", Testo.VERDE).clickEvent(ClickEvent.runCommand("/partito accetta"))));
                    p.sendMessage(Testo.msg("invito mandato", Testo.VERDE));
                }
            }
            case "accetta" -> {
                String[] inv = inviti.remove(io);
                if (inv == null || di(io) != null) p.sendMessage(Testo.msg("nessun invito", Testo.ROSSO));
                else {
                    entra(io, p.getName(), inv[0], 0);
                    p.sendMessage(Testo.msg("sei nel partito " + nome(inv[0]) + " come simpatizzante", Testo.VERDE));
                    avvisa(inv[0], p.getName() + " si e' iscritto");
                }
            }
            case "promuovi", "retrocedi", "rimuovi" -> {
                UUID t = a.length > 1 ? trova(a[1]) : null;
                if (t == null || !staff && (mio == null || grado(io) < 3 || !mio.equals(di(t)))) {
                    p.sendMessage(Testo.msg(mio == null && !staff ? "non sei in un partito" : "solo il segretario, per i suoi iscritti", Testo.ROSSO));
                    return;
                }
                String partito = di(t);
                int nuovo = grado(t) + (sub.equals("promuovi") ? 1 : -1);
                if (sub.equals("rimuovi")) {
                    dati.set("membri." + t, null);
                    salva();
                    avvisa(partito, chiamato(t) + " e' stato espulso");
                    Player x = plugin.getServer().getPlayer(t);
                    if (x != null) x.sendMessage(Testo.msg("sei stato espulso dal partito", Testo.ROSSO));
                } else if (nuovo < 0 || nuovo > 3 || nuovo == 3 && !staff) {
                    p.sendMessage(Testo.msg("grado limite (il segretario lo nomina lo staff)", Testo.ROSSO));
                } else {
                    dati.set("membri." + t + ".grado", nuovo);
                    salva();
                    avvisa(partito, chiamato(t) + ": " + GRADI.get(nuovo));
                }
            }
            case "esci" -> {
                if (mio == null) p.sendMessage(Testo.msg("non sei in un partito", Testo.ROSSO));
                else if (grado(io) == 3 && membri(mio).size() > 1) p.sendMessage(Testo.msg("il segretario non puo' lasciare: passa prima il ruolo", Testo.ROSSO));
                else {
                    dati.set("membri." + io, null);
                    salva();
                    avvisa(mio, p.getName() + " ha lasciato il partito");
                    p.sendMessage(Testo.msg("hai lasciato il partito", Testo.ORO));
                }
            }
            case "segretario" -> {
                Player t = a.length > 2 ? plugin.getServer().getPlayerExact(a[1]) : null;
                if (!staff || t == null || !TUTTI.contains(a[2].toLowerCase())) {
                    p.sendMessage(Testo.msg(staff ? "/partito segretario <giocatore> <" + String.join("|", TUTTI) + ">" : "solo lo staff", Testo.GRIGIO));
                    return;
                }
                entra(t.getUniqueId(), t.getName(), a[2].toLowerCase(), 3);
                plugin.getServer().sendMessage(Testo.msg(t.getName() + " e' il nuovo segretario di " + nome(a[2].toLowerCase()), Testo.ORO));
            }
            default -> p.sendMessage(Testo.msg("/partito info|lista|aggiungi|accetta|promuovi|retrocedi|rimuovi|esci  (chat di partito: /pc <testo>)", Testo.GRIGIO));
        }
    }

    /** Chat riservata agli iscritti. */
    void chat(Player p, String[] a) {
        String mio = di(p.getUniqueId());
        if (mio == null || a.length == 0) {
            p.sendMessage(Testo.msg(mio == null ? "non sei in un partito" : "/pc <testo>", Testo.GRIGIO));
            return;
        }
        for (UUID u : membri(mio)) {
            Player x = plugin.getServer().getPlayer(u);
            if (x == null) continue;
            x.sendMessage(Testo.t("[" + nome(mio) + "] ", Testo.ORO).append(Testo.t(p.getName() + ": ", Testo.AZZURRO))
                    .append(Testo.t(String.join(" ", a), net.kyori.adventure.text.format.NamedTextColor.WHITE)));
            x.playSound(x.getLocation(), Sound.BLOCK_NOTE_BLOCK_HAT, 0.6f, 1.6f);
        }
    }

    List<String> tab(String[] a) {
        List<String> out = new ArrayList<>();
        if (a.length == 1) out.addAll(List.of("info", "lista", "aggiungi", "accetta", "promuovi", "retrocedi", "rimuovi", "esci", "segretario"));
        else if (a.length == 2) plugin.getServer().getOnlinePlayers().forEach(p -> out.add(p.getName()));
        else if (a.length == 3 && a[0].equalsIgnoreCase("segretario")) out.addAll(TUTTI);
        out.removeIf(x -> !x.toLowerCase().startsWith(a[a.length - 1].toLowerCase()));
        return out;
    }
}
