package me.adryh.documenti;

import me.adryh.base.BasePlugin;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Scelte;
import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.title.Title;
import org.bukkit.Bukkit;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.event.Cancellable;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.EntityDamageEvent;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.event.inventory.InventoryOpenEvent;
import org.bukkit.event.player.PlayerCommandPreprocessEvent;
import org.bukkit.event.player.PlayerDropItemEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerItemConsumeEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerSwapHandItemsEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/** Shift + tasto destro su un giocatore: controlla, scambia, rapina. */
final class Interazioni implements Listener {
    private static final long MINUTO = 60_000;
    private static final double DISTANZA_SCAMBIO = 8;

    private record Richiesta(UUID da, long scade) {}

    private static final class Scambio {
        Player a, b;
        Menu menu;
        boolean okA, okB, finito;
    }

    private static final class Rapina {
        Player ladro, vittima;
        Menu menu;
        long scade;
        boolean finita;
        /** casella dell'inventario della vittima e com'era quando e' iniziata. */
        final Map<Integer, ItemStack> foto = new HashMap<>();
        final Set<Integer> scelte = new LinkedHashSet<>();
    }

    private final DocumentiPlugin plugin;
    private final BasePlugin base;
    private final Map<UUID, Richiesta> richieste = new HashMap<>();
    private final Map<UUID, Scambio> scambi = new HashMap<>();
    private final Map<UUID, Rapina> ladri = new HashMap<>(), vittime = new HashMap<>();
    private final Map<UUID, Long> attesa = new HashMap<>(), protetti = new HashMap<>();

    Interazioni(DocumentiPlugin plugin, BasePlugin base) {
        this.plugin = plugin;
        this.base = base;
        Bukkit.getScheduler().runTaskTimer(plugin, this::sorveglia, 5L, 5L);
    }

    boolean rapinato(Player p) {
        return vittime.containsKey(p.getUniqueId());
    }

    private boolean occupato(Player p) {
        UUID id = p.getUniqueId();
        return scambi.containsKey(id) || ladri.containsKey(id) || vittime.containsKey(id);
    }

    private static boolean entro(Player a, Player b, double metri) {
        return a.getWorld().equals(b.getWorld()) && a.getLocation().distanceSquared(b.getLocation()) <= metri * metri;
    }

    // ------------------------------------------------------------------ menu rapido

    @EventHandler(ignoreCancelled = true)
    public void onGiocatore(PlayerInteractEntityEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        if (!(e.getRightClicked() instanceof Player altro) || e.getHand() != EquipmentSlot.HAND
                || me.adryh.base.Percorso.in(e.getPlayer().getUniqueId()) || me.adryh.base.Percorso.in(altro.getUniqueId())) return;
        Player p = e.getPlayer();
        if (!p.isSneaking() || altro.hasMetadata("NPC") || !altro.isOnline() || occupato(p)) return;
        e.setCancelled(true);
        Menu m = new Menu("rapido", "");
        voce(m, "s0", "controlla giocatore", "documenti (forze dell'ordine)", Testo.AZZURRO, p, altro,
                () -> plugin.controlla(p, altro));
        voce(m, "s1", "scambia", "chiedi di scambiare oggetti", Testo.VERDE, p, altro, () -> chiedi(p, altro));
        voce(m, "s2", "rapina", "prendi fino a 3 oggetti", Testo.ROSSO, p, altro, () -> rapina(p, altro));
        m.apri(p);
    }

    private void voce(Menu m, String zona, String nome, String cosa, net.kyori.adventure.text.format.TextColor colore,
                      Player p, Player altro, Runnable azione) {
        for (int s : m.zona(zona)) {
            m.metti(s, Oggetti.vuoto(Testo.t(nome, colore), Testo.t(cosa, Testo.GRIGIO),
                    Testo.n(altro.getName(), NamedTextColor.WHITE)), c -> {
                p.closeInventory();
                if (altro.isOnline() && entro(p, altro, DISTANZA_SCAMBIO)) azione.run();
                else p.sendMessage(Testo.msg("si e' allontanato", Testo.ROSSO));
            });
        }
    }

    // ------------------------------------------------------------------ scambio

    private void chiedi(Player da, Player a) {
        if (occupato(da) || occupato(a)) {
            da.sendMessage(Testo.msg("uno di voi due e' occupato", Testo.ROSSO));
            return;
        }
        richieste.put(a.getUniqueId(), new Richiesta(da.getUniqueId(), System.currentTimeMillis() + 30_000));
        da.sendMessage(Testo.msg("richiesta di scambio mandata a " + a.getName(), Testo.VERDE));
        a.sendMessage(Testo.msg(da.getName() + " vuole scambiare con te ", Testo.AZZURRO)
                .append(Testo.t("[accetta]", Testo.VERDE).clickEvent(ClickEvent.runCommand("/scambio accetta")))
                .append(Component.space())
                .append(Testo.t("[rifiuta]", Testo.ROSSO).clickEvent(ClickEvent.runCommand("/scambio rifiuta"))));
        a.playSound(a.getLocation(), Sound.BLOCK_NOTE_BLOCK_PLING, 1f, 1.4f);
    }

    void risposta(Player p, String[] a) {
        Richiesta r = richieste.remove(p.getUniqueId());
        Player da = r == null ? null : Bukkit.getPlayer(r.da());
        if (da == null || r.scade() < System.currentTimeMillis()) {
            p.sendMessage(Testo.msg("nessuna richiesta di scambio", Testo.ROSSO));
        } else if (a.length == 1 && a[0].equalsIgnoreCase("rifiuta")) {
            da.sendMessage(Testo.msg(p.getName() + " ha rifiutato lo scambio", Testo.ROSSO));
            p.sendMessage(Testo.msg("scambio rifiutato", Testo.GRIGIO));
        } else if (occupato(p) || occupato(da) || !entro(p, da, DISTANZA_SCAMBIO)) {
            p.sendMessage(Testo.msg("siete occupati o troppo lontani", Testo.ROSSO));
        } else {
            apriScambio(da, p);
        }
    }

    private void apriScambio(Player a, Player b) {
        a.closeInventory();
        b.closeInventory();
        Scambio s = new Scambio();
        s.a = a;
        s.b = b;
        s.menu = new Menu("scambio", a.getName() + " - " + b.getName());
        s.menu.quandoChiude(() -> annulla(s, "scambio annullato"));
        scambi.put(a.getUniqueId(), s);
        scambi.put(b.getUniqueId(), s);
        disegna(s);
        s.menu.apri(a);
        s.menu.apri(b);
    }

    private void disegna(Scambio s) {
        Menu m = s.menu;
        lato(m, "conferma_a", m.zona("nomi").get(0), s.a, s.okA);
        lato(m, "conferma_b", m.zona("nomi").get(1), s.b, s.okB);
        for (int c : m.zona("annulla")) m.metti(c, Oggetti.vuoto(Testo.t("annulla lo scambio", Testo.ROSSO)));
    }

    private void lato(Menu m, String zona, int testa, Player p, boolean ok) {
        Component stato = ok ? Testo.t("ha confermato", Testo.VERDE) : Testo.t("sta scegliendo", Testo.ORO);
        m.metti(testa, Oggetti.testa(p, Testo.n(p.getName(), NamedTextColor.WHITE), stato));
        for (int c : m.zona(zona)) m.metti(c, Oggetti.vuoto(Testo.t("conferma di " + p.getName(), Testo.VERDE), stato));
    }

    /** Il click di uno dei due, un tick dopo (BasePlugin lo ha gia' annullato). */
    private void scambia(Scambio s, Player p, boolean sopra, int casella) {
        if (s.finito || p.getOpenInventory().getTopInventory().getHolder() != s.menu) return;
        boolean primo = p.equals(s.a);
        List<Integer> mie = s.menu.zona(primo ? "mie" : "sue");
        var banco = s.menu.getInventory();
        if (!sopra) {
            ItemStack item = p.getInventory().getItem(casella);
            if (item == null || item.getType().isAir()) return;
            if (Documento.uno(Oggetti.tipo(item))) {
                p.sendMessage(Testo.msg("i documenti non si scambiano", Testo.ROSSO));
                return;
            }
            Integer libera = mie.stream().filter(c -> banco.getItem(c) == null).findFirst().orElse(null);
            if (libera == null) return;
            banco.setItem(libera, item.clone());
            p.getInventory().setItem(casella, null);
            s.okA = s.okB = false;
        } else if (mie.contains(casella) && banco.getItem(casella) != null) {
            ItemStack item = banco.getItem(casella);
            banco.setItem(casella, null);
            dai(p, item);
            s.okA = s.okB = false;
        } else if (s.menu.zona(primo ? "conferma_a" : "conferma_b").contains(casella)) {
            if (primo) s.okA = !s.okA;
            else s.okB = !s.okB;
            p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.5f, 1.4f);
        } else if (s.menu.zona("annulla").contains(casella)) {
            annulla(s, "scambio annullato");
            return;
        }
        if (s.okA && s.okB) concludi(s);
        else disegna(s);
    }

    private static void dai(Player p, ItemStack item) {
        p.getInventory().addItem(item).values().forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
    }

    private List<ItemStack> ritira(Scambio s, String zona) {
        List<ItemStack> out = new ArrayList<>();
        for (int c : s.menu.zona(zona)) {
            ItemStack item = s.menu.getInventory().getItem(c);
            if (item != null) out.add(item);
            s.menu.getInventory().setItem(c, null);
        }
        return out;
    }

    private void concludi(Scambio s) {
        List<ItemStack> daA = ritira(s, "mie"), daB = ritira(s, "sue");
        chiudi(s);
        daA.forEach(i -> dai(s.b, i));
        daB.forEach(i -> dai(s.a, i));
        for (Player p : List.of(s.a, s.b)) {
            p.sendMessage(Testo.msg("scambio completato", Testo.VERDE));
            p.playSound(p.getLocation(), Sound.ENTITY_PLAYER_LEVELUP, 0.7f, 1.8f);
        }
    }

    private void annulla(Scambio s, String perche) {
        if (s.finito) return;
        List<ItemStack> daA = ritira(s, "mie"), daB = ritira(s, "sue");
        chiudi(s);
        daA.forEach(i -> dai(s.a, i));
        daB.forEach(i -> dai(s.b, i));
        for (Player p : List.of(s.a, s.b)) p.sendMessage(Testo.msg(perche, Testo.ROSSO));
    }

    /** Segna lo scambio come finito e chiude il banco (al tick dopo, si puo' essere dentro una chiusura). */
    private void chiudi(Scambio s) {
        s.finito = true;
        scambi.remove(s.a.getUniqueId());
        scambi.remove(s.b.getUniqueId());
        Runnable via = () -> {
            for (Player p : List.of(s.a, s.b)) {
                if (p.isOnline() && p.getOpenInventory().getTopInventory().getHolder() == s.menu) p.closeInventory();
            }
        };
        if (plugin.isEnabled()) Bukkit.getScheduler().runTask(plugin, via);
        else via.run();
    }

    // ------------------------------------------------------------------ rapina

    private void rapina(Player ladro, Player vittima) {
        long ora = System.currentTimeMillis();
        double distanza = plugin.getConfig().getDouble("rapina.distanza", 4.5);
        long resta = attesa.getOrDefault(ladro.getUniqueId(), 0L) - ora;
        if (resta > 0) {
            ladro.sendMessage(Testo.msg("puoi rapinare di nuovo tra " + (resta / MINUTO + 1) + " minuti", Testo.ROSSO));
        } else if (protetti.getOrDefault(vittima.getUniqueId(), 0L) > ora) {
            ladro.sendMessage(Testo.msg("e' stato rapinato da poco", Testo.ROSSO));
        } else if (occupato(ladro) || vittime.containsKey(vittima.getUniqueId()) || ladri.containsKey(vittima.getUniqueId())
                || vittima.isDead()) {
            ladro.sendMessage(Testo.msg("non puoi rapinarlo adesso", Testo.ROSSO));
        } else if (!entro(ladro, vittima, distanza)) {
            ladro.sendMessage(Testo.msg("avvicinati di piu'", Testo.ROSSO));
        } else {
            inizia(ladro, vittima);
        }
    }

    private void inizia(Player ladro, Player vittima) {
        Scambio s = scambi.get(vittima.getUniqueId());
        if (s != null) annulla(s, "scambio annullato");
        vittima.closeInventory();
        int secondi = Math.max(10, plugin.getConfig().getInt("rapina.secondi", 30));
        Rapina r = new Rapina();
        r.ladro = ladro;
        r.vittima = vittima;
        r.scade = System.currentTimeMillis() + secondi * 1000L;
        // le 36 caselle: prima lo zaino, sotto la hotbar
        for (int i = 0; i < 36; i++) {
            int casella = i < 27 ? 9 + i : i - 27;
            ItemStack item = vittima.getInventory().getItem(casella);
            if (item != null && !item.getType().isAir() && !Documento.uno(Oggetti.tipo(item))
                    && !Oggetti.intoccabile(item)) {
                r.foto.put(casella, item.clone());
            }
        }
        r.menu = new Menu("rapina", "rapina a " + vittima.getName());
        r.menu.quandoChiude(() -> interrompi(r, "rapina interrotta"));
        ladri.put(ladro.getUniqueId(), r);
        vittime.put(vittima.getUniqueId(), r);
        attesa.put(ladro.getUniqueId(), System.currentTimeMillis()
                + plugin.getConfig().getLong("rapina.attesa-rapinatore-minuti", 5) * MINUTO);
        if (plugin.getConfig().getBoolean("rapina.cecita", true)) {
            vittima.addPotionEffect(new PotionEffect(PotionEffectType.BLINDNESS, secondi * 20 + 20, 0, false, false, false));
        }
        vittima.showTitle(Title.title(Testo.t("ti stanno rapinando!", Testo.ROSSO),
                Testo.t("non muoverti troppo... o scappa!", NamedTextColor.WHITE)));
        vittima.sendMessage(Testo.msg(ladro.getName() + " ti sta rapinando!", Testo.ROSSO));
        vittima.playSound(vittima.getLocation(), Sound.ENTITY_ELDER_GUARDIAN_CURSE, 0.6f, 1.4f);
        ladro.showTitle(Title.title(Component.empty(), Testo.t("stai rapinando " + vittima.getName(), Testo.ROSSO)));
        ladro.sendMessage(Testo.msg("scegli fino a 3 cose e premi fine rapina: hai " + secondi + " secondi", Testo.ORO));
        plugin.getLogger().info(ladro.getName() + " sta rapinando " + vittima.getName());
        disegna(r);
        r.menu.apri(ladro);
    }

    private void disegna(Rapina r) {
        Menu m = r.menu;
        List<Integer> bottino = m.zona("bottino");
        for (int i = 0; i < bottino.size(); i++) {
            int casella = i < 27 ? 9 + i : i - 27;
            ItemStack item = r.foto.get(casella);
            if (item == null) continue;
            ItemStack mostra = item.clone();
            if (r.scelte.contains(casella)) {
                ItemMeta meta = mostra.getItemMeta();
                meta.setEnchantmentGlintOverride(true);
                meta.lore(List.of(Testo.t("scelto! clicca per lasciarlo", Testo.ORO)));
                mostra.setItemMeta(meta);
            }
            m.metti(bottino.get(i), mostra, c -> {
                if (!r.scelte.remove(casella)) {
                    if (r.scelte.size() < 3) r.scelte.add(casella);
                    else r.ladro.sendMessage(Testo.msg("al massimo 3 cose", Testo.ROSSO));
                }
                disegna(r);
            });
        }
        List<Integer> presi = m.zona("presi");
        List<Integer> scelte = new ArrayList<>(r.scelte);
        for (int i = 0; i < presi.size(); i++) {
            m.metti(presi.get(i), i < scelte.size() ? r.foto.get(scelte.get(i)).clone() : null);
        }
        for (int s : m.zona("fine")) {
            m.metti(s, Oggetti.vuoto(Testo.t("fine rapina", Testo.ROSSO),
                    Testo.t("prendi " + r.scelte.size() + " cose e scappa", Testo.GRIGIO)), c -> concludi(r));
        }
    }

    private void concludi(Rapina r) {
        if (r.finita) return;
        int prese = 0;
        for (int casella : r.scelte) {
            ItemStack ora = r.vittima.getInventory().getItem(casella);
            if (ora == null || !ora.equals(r.foto.get(casella))) continue;     // nel frattempo e' cambiata
            r.vittima.getInventory().setItem(casella, null);
            dai(r.ladro, ora);
            prese++;
        }
        finisci(r);
        r.ladro.closeInventory();
        r.ladro.sendMessage(Testo.msg("rapina finita: " + prese + " cose nel tuo inventario", Testo.VERDE));
        r.vittima.sendMessage(Testo.msg("rapina finita: ti hanno preso " + prese + " cose", Testo.ROSSO));
    }

    private void interrompi(Rapina r, String perche) {
        if (r.finita) return;
        finisci(r);
        r.ladro.sendMessage(Testo.msg(perche, Testo.ROSSO));
        r.vittima.sendMessage(Testo.msg(perche, Testo.VERDE));
        Bukkit.getScheduler().runTask(plugin, () -> {
            if (r.ladro.getOpenInventory().getTopInventory().getHolder() == r.menu) r.ladro.closeInventory();
        });
    }

    private void finisci(Rapina r) {
        r.finita = true;
        ladri.remove(r.ladro.getUniqueId());
        vittime.remove(r.vittima.getUniqueId());
        r.vittima.removePotionEffect(PotionEffectType.BLINDNESS);
        protetti.put(r.vittima.getUniqueId(), System.currentTimeMillis()
                + plugin.getConfig().getLong("rapina.protezione-vittima-minuti", 10) * MINUTO);
    }

    private void sorveglia() {
        long ora = System.currentTimeMillis();
        double distanza = plugin.getConfig().getDouble("rapina.distanza", 4.5);
        for (Rapina r : new ArrayList<>(ladri.values())) {
            if (r.ladro.isDead() || r.vittima.isDead()) interrompi(r, "rapina interrotta");
            else if (!entro(r.ladro, r.vittima, distanza)) interrompi(r, "rapina fallita: la vittima e' scappata");
            else if (ora > r.scade) interrompi(r, "rapina fallita: tempo scaduto");
        }
        for (Scambio s : new ArrayList<>(scambi.values())) {
            if (!s.finito && !entro(s.a, s.b, DISTANZA_SCAMBIO)) annulla(s, "scambio annullato: troppo lontani");
        }
    }

    // ------------------------------------------------------------------ eventi

    @EventHandler(priority = EventPriority.HIGH)
    public void onClick(InventoryClickEvent e) {
        if (!(e.getWhoClicked() instanceof Player p)) return;
        if (vittime.containsKey(p.getUniqueId())) {
            e.setCancelled(true);
            return;
        }
        Scambio s = scambi.get(p.getUniqueId());
        if (s == null || e.getView().getTopInventory().getHolder() != s.menu) return;
        e.setCancelled(true);
        if (e.getClickedInventory() == null) return;
        boolean sopra = e.getClickedInventory() == e.getView().getTopInventory();
        int casella = e.getSlot();
        Bukkit.getScheduler().runTask(plugin, () -> scambia(s, p, sopra, casella));
    }

    /** Un colpo ferma lo scambio (di chiunque dei due) e la rapina (se colpiscono il ladro). */
    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onColpo(EntityDamageEvent e) {
        if (!(e.getEntity() instanceof Player p)) return;
        Scambio s = scambi.get(p.getUniqueId());
        if (s != null) annulla(s, "scambio annullato");
        Rapina r = ladri.get(p.getUniqueId());
        if (r != null) interrompi(r, "rapina interrotta: il ladro e' stato colpito");
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onEsce(PlayerQuitEvent e) {
        UUID id = e.getPlayer().getUniqueId();
        richieste.remove(id);
        Scambio s = scambi.get(id);
        if (s != null) annulla(s, "scambio annullato");
        Rapina r = ladri.getOrDefault(id, vittime.get(id));
        if (r != null) interrompi(r, "rapina interrotta");
    }

    private void blocca(Player p, Cancellable e) {
        if (vittime.containsKey(p.getUniqueId())) e.setCancelled(true);
    }

    // chi viene rapinato non puo' spostare, buttare o usare le sue cose

    @EventHandler
    public void onTrascina(InventoryDragEvent e) {
        if (e.getWhoClicked() instanceof Player p) blocca(p, e);
    }

    @EventHandler
    public void onApre(InventoryOpenEvent e) {
        if (e.getPlayer() instanceof Player p) blocca(p, e);
    }

    @EventHandler
    public void onButta(PlayerDropItemEvent e) {
        blocca(e.getPlayer(), e);
    }

    @EventHandler
    public void onScambiaMani(PlayerSwapHandItemsEvent e) {
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        blocca(e.getPlayer(), e);
    }

    @EventHandler
    public void onMangia(PlayerItemConsumeEvent e) {
        blocca(e.getPlayer(), e);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onUsa(PlayerInteractEvent e) {
        blocca(e.getPlayer(), e);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onTocca(PlayerInteractEntityEvent e) {
        blocca(e.getPlayer(), e);
    }

    @EventHandler
    public void onComando(PlayerCommandPreprocessEvent e) {
        blocca(e.getPlayer(), e);
    }

    void spegni() {
        for (Scambio s : new ArrayList<>(scambi.values())) annulla(s, "scambio annullato");
        for (Rapina r : new ArrayList<>(ladri.values())) {
            finisci(r);
            r.ladro.closeInventory();
        }
    }
}
