package me.adryh.documenti;

import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Testo;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.ShadowColor;
import org.bukkit.Bukkit;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryCloseEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.event.inventory.PrepareAnvilEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.MenuType;
import org.bukkit.inventory.view.AnvilView;

import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;

/** Le cinque domande scritte nell'incudine, poi il riepilogo. */
final class Registrazione implements Listener {
    private static final int PASSI = 5;
    /** primo carattere delle schermate dell'incudine nel font rp:gui (tools/documenti_pack.py). */
    private static final int CARATTERE = 0xE800;
    private static final String[] DOMANDE = {"scrivi il tuo nome", "scrivi il tuo cognome", "quanti anni hai? (18-90)",
            "sesso: scrivi m oppure f", "quanto sei alto in cm? (130-220)"};

    private static final class Bozza {
        int passo;
        final String[] risposte = new String[PASSI];
        AnvilView vista;
        long chiusa;
    }

    private final DocumentiPlugin plugin;
    private final Map<UUID, Bozza> bozze = new HashMap<>();

    Registrazione(DocumentiPlugin plugin) {
        this.plugin = plugin;
    }

    /** Millisecondi da quando ha chiuso la domanda senza finire. */
    long chiusaDa(Player p) {
        Bozza b = bozze.get(p.getUniqueId());
        return b == null ? Long.MAX_VALUE : System.currentTimeMillis() - b.chiusa;
    }

    boolean aperta(Player p) {
        return di(p.getOpenInventory().getTopInventory()) != null || p.getOpenInventory().getTopInventory().getHolder() instanceof Menu;
    }

    void apri(Player p) {
        Bozza b = bozze.computeIfAbsent(p.getUniqueId(), k -> new Bozza());
        if (b.passo >= PASSI) {
            riepilogo(p, b);
            return;
        }
        char c = (char) (CARATTERE + b.passo * 4);
        // il titolo dell'incudine parte da x=60: si torna indietro di 52 oltre agli 8 soliti
        String sfondo = "" + c + "" + (char) (c + 1) + "" + (char) (c + 2) + ""
                + (char) (c + 3) + "";
        AnvilView v = MenuType.ANVIL.builder().title(Component.text(sfondo).font(Key.key("rp", "gui"))
                .color(NamedTextColor.WHITE).shadowColor(ShadowColor.none())).build(p);
        p.openInventory(v);
        b.vista = v;
        // l'oggetto invisibile senza nome apre la casella di testo vuota
        v.getTopInventory().setItem(0, Oggetti.icona("vuoto", Component.text("")));
        p.sendMessage(Testo.msg(DOMANDE[b.passo] + ", poi clicca la freccia verde", Testo.AZZURRO));
    }

    private Bozza di(Inventory top) {
        for (Bozza b : bozze.values()) {
            if (b.vista != null && b.vista.getTopInventory().equals(top)) return b;
        }
        return null;
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onPrepara(PrepareAnvilEvent e) {
        Bozza b = di(e.getView().getTopInventory());
        if (b == null) return;
        e.getView().setRepairCost(0);
        e.setResult(Oggetti.icona("btn_play", Testo.t("avanti", Testo.VERDE)));
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onClick(InventoryClickEvent e) {
        Bozza b = di(e.getView().getTopInventory());
        if (b == null || !(e.getWhoClicked() instanceof Player p)) return;
        e.setCancelled(true);
        if (e.getRawSlot() != 2) return;
        AnvilView v = b.vista;
        String scritto = v.getRenameText();
        int passo = b.passo;
        Bukkit.getScheduler().runTask(plugin, () -> {
            if (!p.isOnline() || b.vista != v || b.passo != passo) return;
            String valore = valido(passo, scritto == null ? "" : scritto.trim());
            if (valore == null) {
                p.sendMessage(Testo.msg("risposta non valida: " + DOMANDE[passo], Testo.ROSSO));
                p.playSound(p.getLocation(), Sound.ENTITY_VILLAGER_NO, 0.8f, 1f);
            } else {
                b.risposte[passo] = valore;
                b.passo++;
                p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.5f, 1.4f);
            }
            apri(p);
        });
    }

    @EventHandler
    public void onTrascina(InventoryDragEvent e) {
        if (di(e.getView().getTopInventory()) != null) e.setCancelled(true);
    }

    @EventHandler
    public void onChiudi(InventoryCloseEvent e) {
        Bozza b = di(e.getInventory());
        if (b == null) return;
        e.getInventory().clear();           // altrimenti l'oggetto invisibile finirebbe nell'inventario
        b.vista = null;
        b.chiusa = System.currentTimeMillis();
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        bozze.remove(e.getPlayer().getUniqueId());
    }

    void spegni() {
        for (Player p : Bukkit.getOnlinePlayers()) {
            if (di(p.getOpenInventory().getTopInventory()) != null) p.closeInventory();
        }
    }

    private static String valido(int passo, String t) {
        return switch (passo) {
            case 0, 1 -> t.matches("\\p{L}[\\p{L}' ]{1,15}")
                    ? t.substring(0, 1).toUpperCase(Locale.ITALIAN) + t.substring(1) : null;
            case 2 -> numero(t, 18, 90);
            case 3 -> switch (t.toLowerCase(Locale.ITALIAN)) {
                case "m", "maschio", "uomo" -> "M";
                case "f", "femmina", "donna" -> "F";
                default -> null;
            };
            default -> numero(t.toLowerCase(Locale.ITALIAN).replace("cm", "").replace(".", "").replace(",", "").trim(), 130, 220);
        };
    }

    private static String numero(String t, int minimo, int massimo) {
        if (!t.matches("\\d{1,3}")) return null;
        int n = Integer.parseInt(t);
        return n >= minimo && n <= massimo ? String.valueOf(n) : null;
    }

    private void riepilogo(Player p, Bozza b) {
        Persona x = new Persona();
        x.nome = b.risposte[0];
        x.cognome = b.risposte[1];
        x.anni = Integer.parseInt(b.risposte[2]);
        x.sesso = b.risposte[3];
        x.altezza = Integer.parseInt(b.risposte[4]);
        Menu m = new Menu("conferma", "i tuoi dati");
        m.metti(m.casella("centro"), Oggetti.icona("carta_identita", Testo.n(x.completo(), Testo.ORO), List.of(
                DocumentiPlugin.riga("anni", String.valueOf(x.anni)), DocumentiPlugin.riga("sesso", x.sesso),
                DocumentiPlugin.riga("altezza", x.altezza + " cm"))));
        for (int s : m.zona("no")) {
            m.metti(s, Oggetti.vuoto(Testo.t("ricomincia", Testo.ROSSO)), c -> {
                bozze.remove(p.getUniqueId());
                apri(p);
            });
        }
        for (int s : m.zona("si")) {
            m.metti(s, Oggetti.vuoto(Testo.t("conferma", Testo.VERDE)), c -> {
                p.closeInventory();
                bozze.remove(p.getUniqueId());
                plugin.registra(p, x);
            });
        }
        m.quandoChiude(() -> b.chiusa = System.currentTimeMillis());
        m.apri(p);
    }
}
