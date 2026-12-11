package me.adryh.citta;

import io.papermc.paper.event.player.AsyncChatEvent;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ThreadLocalRandom;
import java.util.function.Consumer;

/** Telefoni base, pro e pro max con SIM Iliad. */
final class Telefono implements Listener {
    private record App(String icona, String nome, int livello) {}

    private static final List<App> APP = List.of(
            new App("messaggi", "Messaggi", 1), new App("banca", "Banca", 1), new App("numero", "Il mio numero", 1),
            new App("112", "112", 1), new App("cartina", "Cartina", 2), new App("lavoro", "Lavoro", 2),
            new App("taxi", "Taxi", 2), new App("meteo", "Meteo", 2), new App("bonifico", "Bonifico", 3),
            new App("garage", "Garage", 3), new App("azienda", "Azienda", 3), new App("annunci", "Pubblicita'", 3));
    private static final double COSTO_ANNUNCIO = 20;

    private final CittaPlugin plugin;
    private final NamespacedKey numero;
    /** chi sta scrivendo in chat per un'app. */
    private final Map<UUID, Consumer<String>> attesa = new ConcurrentHashMap<>();

    Telefono(CittaPlugin plugin) {
        this.plugin = plugin;
        numero = new NamespacedKey(plugin, "numero");
    }

    // ------------------------------------------------------------------ oggetti

    ItemStack telefono(String modello) {
        String nome = switch (modello) {
            case "pro" -> "Telefono Pro";
            case "max" -> "Telefono Pro Max";
            default -> "Telefono Base";
        };
        return Oggetti.attrezzo("telefono_" + modello, Testo.t(nome, NamedTextColor.WHITE), righe(null));
    }

    ItemStack sim() {
        String n = "351 " + ThreadLocalRandom.current().nextInt(1_000_000, 10_000_000);
        ItemStack i = Oggetti.attrezzo("sim", Testo.t("SIM Iliad", Testo.ROSSO),
                Testo.n(n, NamedTextColor.WHITE), Testo.t("click destro per inserirla nel telefono", Testo.GRIGIO));
        scrivi(i, n);
        return i;
    }

    private static List<Component> righe(String n) {
        return n == null ? List.of(Testo.t("senza SIM", Testo.ROSSO))
                : List.of(Testo.n(n, NamedTextColor.WHITE), Testo.t("click destro per aprirlo", Testo.GRIGIO));
    }

    private void scrivi(ItemStack i, String n) {
        ItemMeta m = i.getItemMeta();
        m.getPersistentDataContainer().set(numero, PersistentDataType.STRING, n);
        i.setItemMeta(m);
    }

    private String numero(ItemStack i) {
        return i == null || !i.hasItemMeta() ? null : i.getItemMeta().getPersistentDataContainer().get(numero, PersistentDataType.STRING);
    }

    private static int livello(ItemStack i) {
        String t = Oggetti.tipo(i);
        if (t == null) return 0;
        return switch (t) {
            case "telefono_base" -> 1;
            case "telefono_pro" -> 2;
            case "telefono_max" -> 3;
            default -> 0;
        };
    }

    /** Chi ha addosso il telefono con quel numero. */
    private Player trova(String n) {
        String cifre = n.replaceAll("\\D", "");
        for (Player p : plugin.getServer().getOnlinePlayers()) {
            for (ItemStack i : p.getInventory().getContents()) {
                String suo = livello(i) > 0 ? numero(i) : null;
                if (suo != null && suo.replaceAll("\\D", "").equals(cifre)) return p;
            }
        }
        return null;
    }

    private void inserisci(Player p, ItemStack sim) {
        ItemStack scelto = null;
        for (ItemStack i : p.getInventory().getContents()) {
            if (livello(i) == 0) continue;
            if (numero(i) == null) {
                scelto = i;
                break;
            }
            if (scelto == null) scelto = i;
        }
        if (scelto == null) {
            p.sendMessage(Testo.msg("ti serve un telefono: lo trovi al negozio iliad", Testo.ROSSO));
            return;
        }
        String n = numero(sim);
        ItemMeta m = scelto.getItemMeta();
        m.getPersistentDataContainer().set(numero, PersistentDataType.STRING, n);
        m.lore(righe(n));
        scelto.setItemMeta(m);
        sim.setAmount(sim.getAmount() - 1);
        p.sendMessage(Testo.msg("SIM inserita, il tuo numero e' " + n, Testo.VERDE));
        p.playSound(p.getLocation(), Sound.ITEM_ARMOR_EQUIP_IRON, 1f, 1.6f);
    }

    @EventHandler
    public void onUsa(PlayerInteractEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if (e.getAction() != Action.RIGHT_CLICK_AIR && e.getAction() != Action.RIGHT_CLICK_BLOCK) return;
        ItemStack i = e.getItem();
        boolean sim = "sim".equals(Oggetti.tipo(i));
        if (!sim && livello(i) == 0) return;
        e.setCancelled(true);
        if (e.getHand() != EquipmentSlot.HAND) return;
        Player p = e.getPlayer();
        if (sim) {
            inserisci(p, i);
        } else if (numero(i) == null) {
            p.sendMessage(Testo.msg("inserisci una SIM: tienila in mano e click destro", Testo.ROSSO));
        } else {
            apri(p, livello(i), numero(i));
        }
    }

    // ------------------------------------------------------------------ app

    private void apri(Player p, int livello, String mio) {
        Menu m = new Menu("telefono", livello == 3 ? "pro max" : livello == 2 ? "pro" : "telefono");
        m.metti(m.casella("info"), Oggetti.icona("btn_info", Testo.t("iliad", Testo.ROSSO),
                Testo.n(mio, NamedTextColor.WHITE), Testo.n(Testo.euro(plugin.base.banca().saldo(p.getUniqueId())), Testo.ORO)));
        List<Integer> posti = m.zona("app");
        int n = 0;
        for (App a : APP) {
            if (a.livello() > livello || n >= posti.size()) continue;
            m.metti(posti.get(n++), Oggetti.icona("app_" + a.icona(), Testo.t(a.nome(), NamedTextColor.WHITE)),
                    c -> usa(p, a.icona(), mio));
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private void usa(Player p, String app, String mio) {
        p.closeInventory();
        switch (app) {
            case "messaggi" -> chiedi(p, "scrivi in chat: numero e messaggio (es. 351 1234567 ciao)", s -> messaggio(p, mio, s));
            case "banca" -> p.sendMessage(Testo.msg("in banca hai " + Testo.euro(plugin.base.banca().saldo(p.getUniqueId()))
                    + ", in contanti " + Testo.euro(plugin.base.contanti().saldo(p.getUniqueId())), Testo.ORO));
            case "numero" -> p.sendMessage(Testo.msg("il tuo numero: ", Testo.GRIGIO)
                    .append(Testo.n(mio, NamedTextColor.WHITE).clickEvent(net.kyori.adventure.text.event.ClickEvent.copyToClipboard(mio))));
            case "112" -> chiedi(p, "112: scrivi in chat cosa succede",
                    s -> chiamata(p, mio, s, "112", "polizia", "carabinieri", "finanza", "ambulanza"));
            case "taxi" -> chiedi(p, "taxi: scrivi in chat dove devi andare", s -> chiamata(p, mio, s, "TAXI", "taxi"));
            case "cartina" -> plugin.mappa.apri(p);
            case "lavoro" -> p.performCommand("lavoro");
            case "garage" -> p.performCommand("garage");
            case "azienda" -> p.performCommand("azienda");
            case "meteo" -> {
                long ora = (p.getWorld().getTime() / 1000 + 6) % 24;
                String cielo = p.getWorld().isThundering() ? "temporale" : p.getWorld().hasStorm() ? "pioggia" : "sereno";
                p.sendMessage(Testo.msg("a Scirocca sono circa le " + ora + ":00, cielo: " + cielo, Testo.AZZURRO));
            }
            case "bonifico" -> chiedi(p, "bonifico: scrivi in chat nome e importo (es. Mario 50)", s -> bonifico(p, s));
            case "annunci" -> chiedi(p, "pubblicita' (" + Testo.euro(COSTO_ANNUNCIO) + "): scrivi in chat il testo", s -> {
                if (!plugin.soldi(p, COSTO_ANNUNCIO)) return;
                plugin.getServer().broadcast(Testo.msg("pubblicita' (" + mio + "): " + s, Testo.ORO));
            });
            default -> {
            }
        }
    }

    private void messaggio(Player p, String mio, String s) {
        // il numero e' l'inizio fatto di cifre e spazi
        var parti = java.util.regex.Pattern.compile("^\\s*(351[\\s]?\\d{7})\\s+(.+)$").matcher(s);
        if (!parti.matches()) {
            p.sendMessage(Testo.msg("messaggio non inviato: prima il numero, poi il testo", Testo.ROSSO));
            return;
        }
        Player t = trova(parti.group(1));
        if (t == null) {
            p.sendMessage(Testo.msg("il numero non e' raggiungibile", Testo.ROSSO));
            return;
        }
        p.sendMessage(Testo.msg("SMS a " + parti.group(1) + ": " + parti.group(2), Testo.GRIGIO));
        t.sendMessage(Testo.msg("SMS da " + mio + ": ", Testo.AZZURRO).append(Testo.n(parti.group(2), NamedTextColor.WHITE)));
        t.playSound(t.getLocation(), Sound.BLOCK_NOTE_BLOCK_BELL, 1f, 1.5f);
    }

    private void chiamata(Player p, String mio, String testo, String sigla, String... lavori) {
        List<Player> chi = plugin.inServizio(lavori);
        if (chi.isEmpty()) {
            p.sendMessage(Testo.msg("nessuno in servizio al momento", Testo.ROSSO));
            return;
        }
        var l = p.getLocation();
        String dove = l.getBlockX() + " " + l.getBlockY() + " " + l.getBlockZ();
        for (Player t : new ArrayList<>(chi)) {
            t.sendMessage(Testo.msg(sigla + " da " + mio + " (" + dove + "): " + testo, Testo.ROSSO));
            t.playSound(t.getLocation(), Sound.BLOCK_NOTE_BLOCK_PLING, 1f, 1.8f);
        }
        p.sendMessage(Testo.msg("chiamata inviata", Testo.VERDE));
    }

    private void bonifico(Player p, String s) {
        String[] a = s.trim().split("\\s+");
        Player t = a.length == 2 ? plugin.getServer().getPlayerExact(a[0]) : null;
        if (t == null || t.equals(p) || !a[1].matches("\\d{1,7}") || Integer.parseInt(a[1]) <= 0) {
            p.sendMessage(Testo.msg("bonifico annullato: servono il nome di chi e' online e l'importo", Testo.ROSSO));
            return;
        }
        int euro = Integer.parseInt(a[1]);
        if (!plugin.soldi(p, euro)) return;
        plugin.base.banca().versa(t.getUniqueId(), euro);
        p.sendMessage(Testo.msg("bonifico di " + Testo.euro(euro) + " a " + t.getName() + " eseguito", Testo.VERDE));
        t.sendMessage(Testo.msg("bonifico di " + Testo.euro(euro) + " da " + p.getName(), Testo.VERDE));
    }

    private void chiedi(Player p, String domanda, Consumer<String> risposta) {
        attesa.put(p.getUniqueId(), risposta);
        p.sendMessage(Testo.msg(domanda + " - oppure \"annulla\"", Testo.AZZURRO));
        plugin.getServer().getScheduler().runTaskLater(plugin, () -> attesa.remove(p.getUniqueId(), risposta), 600L);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onChat(AsyncChatEvent e) {
        Consumer<String> r = attesa.remove(e.getPlayer().getUniqueId());
        if (r == null) return;
        e.setCancelled(true);
        String testo = PlainTextComponentSerializer.plainText().serialize(e.message());
        if (testo.equalsIgnoreCase("annulla")) return;
        plugin.getServer().getScheduler().runTask(plugin, () -> r.accept(testo));
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        attesa.remove(e.getPlayer().getUniqueId());
    }
}
