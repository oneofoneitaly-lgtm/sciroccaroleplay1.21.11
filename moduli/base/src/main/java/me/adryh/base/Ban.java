package me.adryh.base;

import io.papermc.paper.ban.BanListType;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextColor;
import org.bukkit.BanEntry;
import org.bukkit.Bukkit;
import org.bukkit.ban.ProfileBanList;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.AsyncPlayerPreLoginEvent;
import org.bukkit.event.player.PlayerKickEvent;

import java.time.Duration;
import java.time.Instant;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.Date;

/** La schermata di chi e' bannato: motivo, durata, staffer e dove fare ricorso. Vale per ogni /ban. */
final class Ban implements Listener {
    private final BasePlugin base;

    Ban(BasePlugin base) {
        this.base = base;
    }

    private BanEntry<?> voce(com.destroystokyo.paper.profile.PlayerProfile profilo) {
        ProfileBanList lista = Bukkit.getBanList(BanListType.PROFILE);
        return lista.getBanEntry(profilo);
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onAccesso(AsyncPlayerPreLoginEvent e) {
        BanEntry<?> v = voce(e.getPlayerProfile());
        if (v != null) e.disallow(AsyncPlayerPreLoginEvent.Result.KICK_BANNED, schermata(v));
    }

    /** Il ban dato mentre il giocatore e' dentro. */
    @EventHandler(priority = EventPriority.HIGHEST, ignoreCancelled = true)
    public void onEspulso(PlayerKickEvent e) {
        BanEntry<?> v = voce(e.getPlayer().getPlayerProfile());
        if (v == null) return;
        e.reason(schermata(v));
        e.leaveMessage(Component.empty());
    }

    private Component schermata(BanEntry<?> v) {
        String motivo = pulito(v.getReason(), "nessun motivo indicato");
        String staffer = pulito(v.getSource(), "staff");
        if (staffer.equals("Server") || staffer.equals("CONSOLE") || staffer.equals("Console")) staffer = "console";
        Date fine = v.getExpiration();
        String durata = "permanente", scadenza = "mai";
        if (fine != null) {
            Duration d = Duration.between(Instant.now(), fine.toInstant()).plusSeconds(59);
            long g = d.toDays(), h = d.toHoursPart(), min = d.toMinutesPart();
            durata = (g > 0 ? g + (g == 1 ? " giorno " : " giorni ") : "") + (h > 0 ? h + (h == 1 ? " ora " : " ore ") : "")
                    + (min > 0 || g + h == 0 ? min + " min" : "");
            durata = durata.trim();
            scadenza = DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm").withZone(ZoneId.of("Europe/Rome")).format(fine.toInstant());
        }
        String discord = base.getConfig().getString("tab.discord", "").replace("https://", "");
        TextColor linea = TextColor.color(0x5B6478);
        return Component.text()
                .append(Testo.t("scirocca roleplay", Testo.ORO)).append(Component.newline())
                .append(Component.text("━━━━━━━━━━━━━━━━━━━━━━━━", linea)).append(Component.newline())
                .append(Testo.t("sei stato bannato", Testo.ROSSO)).append(Component.text("\n\n"))
                .append(riga("motivo", Testo.n(motivo, NamedTextColor.WHITE)))
                .append(riga("durata", Testo.t(durata, NamedTextColor.WHITE)))
                .append(riga("scadenza", Testo.n(scadenza, NamedTextColor.WHITE)))
                .append(riga("staffer", Testo.n(staffer, Testo.AZZURRO)))
                .append(Component.newline())
                .append(Testo.t("pensi che il ban sia ingiusto?", Testo.GRIGIO)).append(Component.newline())
                .append(Testo.t("apri un ticket di unban sul nostro discord", Testo.GRIGIO)).append(Component.newline())
                .append(Testo.n(discord, Testo.VERDE)).append(Component.newline())
                .append(Component.text("━━━━━━━━━━━━━━━━━━━━━━━━", linea))
                .build();
    }

    private static Component riga(String nome, Component valore) {
        return Component.text().append(Testo.t(nome + "  ", Testo.ORO)).append(valore).append(Component.newline()).build();
    }

    /** Toglie i codici colore che mettono altri plugin. */
    private static String pulito(String s, String vuoto) {
        if (s == null) return vuoto;
        String t = s.replaceAll("§.", "").replaceAll("<[^>]{1,30}>", "").trim();
        return t.isEmpty() ? vuoto : t;
    }
}
