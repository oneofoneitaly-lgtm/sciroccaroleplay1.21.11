package me.adryh.base;

import io.papermc.paper.event.player.AsyncChatEvent;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import org.bukkit.Bukkit;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.plugin.Plugin;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.Consumer;

/** Chiede di scrivere qualcosa in chat: il messaggio non lo legge nessun altro. */
public final class Domande implements Listener {
    private record Attesa(Consumer<String> risposta, long scade) {}

    private static final Map<UUID, Attesa> ATTESE = new ConcurrentHashMap<>();
    private static Plugin plugin;

    Domande(Plugin p) {
        plugin = p;
    }

    public static void chat(Player p, String domanda, Consumer<String> risposta) {
        p.closeInventory();
        ATTESE.put(p.getUniqueId(), new Attesa(risposta, System.currentTimeMillis() + 120_000));
        p.sendMessage(Testo.msg(domanda, Testo.ORO));
        p.sendMessage(Testo.msg("scrivilo in chat (lo legge solo lo staff). \"annulla\" per uscire", Testo.GRIGIO));
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onChat(AsyncChatEvent e) {
        Attesa a = ATTESE.remove(e.getPlayer().getUniqueId());
        if (a == null || a.scade() < System.currentTimeMillis()) return;
        e.setCancelled(true);
        String testo = PlainTextComponentSerializer.plainText().serialize(e.originalMessage()).trim();
        Player p = e.getPlayer();
        Bukkit.getScheduler().runTask(plugin, () -> {
            if (!p.isOnline()) return;
            if (testo.isEmpty() || testo.equalsIgnoreCase("annulla")) p.sendMessage(Testo.msg("annullato", Testo.GRIGIO));
            else a.risposta().accept(testo.length() > 200 ? testo.substring(0, 200) : testo);
        });
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        ATTESE.remove(e.getPlayer().getUniqueId());
    }
}
