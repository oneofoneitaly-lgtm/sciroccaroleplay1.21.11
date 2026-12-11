package me.adryh.annunci;

import me.adryh.base.Percorso;
import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.TextReplacementConfig;
import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;

import java.util.List;
import java.util.regex.Pattern;

/** Annunci automatici in chat: consigli di gioco e Discord - @Adryh01 */
public final class AnnunciPlugin extends JavaPlugin {
    private static final Pattern LINK = Pattern.compile("https?://\\S+");
    private BukkitTask task;
    private int prossimo;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        getCommand("pubblicita").setExecutor(new Pubblicita(this));
        avvia();
    }

    private void avvia() {
        if (task != null) task.cancel();
        long tick = Math.max(1, getConfig().getInt("ogni-minuti", 5)) * 1200L;
        task = getServer().getScheduler().runTaskTimer(this, this::annuncia, tick, tick);
    }

    private static Component riga(String testo) {
        return LegacyComponentSerializer.legacyAmpersand().deserialize(testo)
                .replaceText(TextReplacementConfig.builder().match(LINK)
                        .replacement((m, b) -> Component.text(m.group()).color(Testo.AZZURRO)
                                .clickEvent(ClickEvent.openUrl(m.group()))).build());
    }

    private void annuncia() {
        List<String> elenco = getConfig().getStringList("annunci");
        if (elenco.isEmpty()) return;
        Component messaggio = Component.text()
                .append(Component.newline())
                .append(Testo.t("  scirocca ", Testo.ORO))
                .append(Component.text("» ", NamedTextColor.DARK_GRAY))
                .append(riga(elenco.get(Math.floorMod(prossimo++, elenco.size()))))
                .append(Component.newline())
                .build();
        for (Player p : getServer().getOnlinePlayers()) {
            if (Percorso.in(p.getUniqueId())) continue;          // non disturbare chi sta arrivando
            p.sendMessage(messaggio);
            p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_PLING, 0.25f, 1.8f);
        }
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (a.length == 1 && a[0].equalsIgnoreCase("ricarica")) {
            reloadConfig();
            avvia();
            s.sendMessage(Testo.msg("annunci ricaricati", Testo.VERDE));
        } else if (a.length == 1 && a[0].equalsIgnoreCase("prova")) {
            annuncia();
        } else {
            s.sendMessage(Testo.msg("/annunci prova | ricarica", Testo.GRIGIO));
        }
        return true;
    }
}
