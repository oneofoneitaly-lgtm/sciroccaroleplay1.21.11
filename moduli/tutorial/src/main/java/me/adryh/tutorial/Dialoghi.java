package me.adryh.tutorial;

import net.kyori.adventure.text.Component;
import org.bukkit.Sound;
import org.bukkit.entity.Player;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Consumer;

/** I dialoghi sopra la hotbar: clic sinistro per andare avanti, rotella per scegliere SI o NO. */
final class Dialoghi {
    private static final class Sessione {
        List<Testi.Pagina> pagine;
        int pagina;
        int scelta;                 // 0 si, 1 no
        long mostrata;
        int lettere;                // quante sono gia' comparse
        Consumer<Boolean> fine;     // true = finito (o SI), false = NO
    }

    private final TutorialPlugin plugin;
    private final Map<UUID, Sessione> aperte = new HashMap<>();

    Dialoghi(TutorialPlugin plugin) {
        this.plugin = plugin;
        plugin.getServer().getScheduler().runTaskTimer(plugin, this::batti, 1L, 1L);
    }

    /** Il testo si scrive da solo, due lettere per tick, con il ticchettio. */
    private int giri;

    private void batti() {
        giri++;
        for (var voce : aperte.entrySet()) {
            Sessione s = voce.getValue();
            Testi.Pagina pag = s.pagine.get(s.pagina);
            Player p = plugin.getServer().getPlayer(voce.getKey());
            if (p == null) continue;
            if (s.lettere >= pag.lettere()) {
                if (giri % 20 == 0) mostra(p, s);       // il testo sopra la hotbar svanisce: si rimanda
                continue;
            }
            s.lettere = Math.min(pag.lettere(), s.lettere + 2);
            p.playSound(p.getLocation(), Sound.BLOCK_WOODEN_BUTTON_CLICK_ON, 0.22f,
                    1.6f + (float) Math.random() * 0.4f);
            mostra(p, s);
        }
    }

    boolean parla(Player p) {
        return aperte.containsKey(p.getUniqueId());
    }

    void apri(Player p, List<Testi.Pagina> pagine, Consumer<Boolean> fine) {
        if (pagine.isEmpty()) return;
        Sessione s = new Sessione();
        s.pagine = pagine;
        s.fine = fine;
        s.mostrata = System.currentTimeMillis();
        aperte.put(p.getUniqueId(), s);
        plugin.blocca(p);
        p.getInventory().setHeldItemSlot(p.getInventory().getHeldItemSlot());
        suono(p);
        mostra(p, s);
    }

    private static void suono(Player p) {
        p.playSound(p.getLocation(), Sound.ENTITY_VILLAGER_AMBIENT, 0.35f, 1.15f);
    }

    private void mostra(Player p, Sessione s) {
        Testi.Pagina pag = s.pagine.get(s.pagina);
        p.sendActionBar(plugin.testi().dialogo(pag, s.lettere, s.scelta));
    }

    /** Il testo sopra la hotbar svanisce da solo: si rimanda di continuo. */
    void rinfresca(Player p) {
        Sessione s = aperte.get(p.getUniqueId());
        if (s != null) mostra(p, s);
    }

    void rotella(Player p) {
        Sessione s = aperte.get(p.getUniqueId());
        if (s == null || !s.pagine.get(s.pagina).scelta()) return;
        s.lettere = s.pagine.get(s.pagina).lettere();
        s.scelta = 1 - s.scelta;
        p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_HAT, 0.5f, 1.4f);
        mostra(p, s);
    }

    void clic(Player p) {
        Sessione s = aperte.get(p.getUniqueId());
        // il clic destro che apre il dialogo muove anche il braccio: si ignora
        if (s == null || System.currentTimeMillis() - s.mostrata < 450) return;
        s.mostrata = System.currentTimeMillis();
        Testi.Pagina pag = s.pagine.get(s.pagina);
        if (s.lettere < pag.lettere()) {            // primo clic: tutto il testo subito
            s.lettere = pag.lettere();
            mostra(p, s);
            return;
        }
        boolean scelta = pag.scelta();
        p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.4f, 1.5f);
        if (!scelta && s.pagina + 1 < s.pagine.size()) {
            s.pagina++;
            s.lettere = 0;
            suono(p);
            mostra(p, s);
            return;
        }
        boolean si = !scelta || s.scelta == 0;
        chiudi(p);
        s.fine.accept(si);
    }

    void chiudi(Player p) {
        if (aperte.remove(p.getUniqueId()) != null) {
            p.sendActionBar(Component.empty());
            plugin.sblocca(p);
        }
    }
}
