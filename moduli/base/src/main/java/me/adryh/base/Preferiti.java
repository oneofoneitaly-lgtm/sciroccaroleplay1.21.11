package me.adryh.base;

import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.ItemFlag;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

import java.util.List;

/** Primo accesso: cibo e bevanda preferiti, 64 di ognuno. */
final class Preferiti implements Listener {
    private static final NamespacedKey FATTO = new NamespacedKey("rp", "preferiti");
    private static final int QUANTI = 64;

    private record Scelta(String modello, String nome, Material base) {}

    private static final List<Scelta> CIBI = List.of(
            new Scelta("hamburger", "hamburger", Material.COOKED_BEEF),
            new Scelta("pizza", "pizza", Material.BREAD),
            new Scelta("hotdog", "hot dog", Material.COOKED_PORKCHOP),
            new Scelta("taco", "taco", Material.COOKED_CHICKEN));
    private static final List<Scelta> BEVANDE = List.of(
            new Scelta("acqua", "bottiglia d'acqua", Material.POTION),
            new Scelta("cola", "cola", Material.POTION),
            new Scelta("aranciata", "aranciata", Material.POTION),
            new Scelta("caffe", "caffe'", Material.POTION));

    private final BasePlugin base;

    Preferiti(BasePlugin base) {
        this.base = base;
    }

    static boolean fatto(Player p) {
        return p.getPersistentDataContainer().has(FATTO, PersistentDataType.BYTE);
    }

    @EventHandler
    public void onEntra(PlayerJoinEvent e) {
        Player p = e.getPlayer();
        if (fatto(p)) return;
        base.getServer().getScheduler().runTaskLater(base, () -> {
            if (p.isOnline() && !fatto(p) && !Percorso.in(p.getUniqueId())) cibo(p);
        }, 100L);
    }

    /** /preferiti: riapre la scelta a chi l'ha chiusa senza finire. */
    void comando(Player p) {
        if (fatto(p)) p.sendMessage(Testo.msg("hai gia' scelto i tuoi preferiti", Testo.ROSSO));
        else cibo(p);
    }

    private static ItemStack alimento(Scelta s) {
        ItemStack item = new ItemStack(s.base(), QUANTI);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", s.modello()));
        m.displayName(Testo.t(s.nome(), NamedTextColor.WHITE));
        m.addItemFlags(ItemFlag.values());
        item.setItemMeta(m);
        return item;
    }

    private void cibo(Player p) {
        menu(p, "cibo", CIBI, c -> bevanda(p, c));
    }

    private void bevanda(Player p, Scelta cibo) {
        menu(p, "bevanda", BEVANDE, b -> {
            p.closeInventory();
            if (fatto(p)) return;
            p.getPersistentDataContainer().set(FATTO, PersistentDataType.BYTE, (byte) 1);
            Sete.dai(p, alimento(cibo));
            Sete.dai(p, Sete.bevanda(b.modello(), b.nome(), QUANTI));
            p.sendMessage(Testo.msg("buon appetito: " + QUANTI + " " + cibo.nome() + " e " + QUANTI + " " + b.nome(), Testo.VERDE));
            p.playSound(p.getLocation(), Sound.ENTITY_PLAYER_BURP, 1f, 1f);
        });
    }

    /** Quattro schede 3x3: l'oggetto grande al centro, tutta la scheda e' cliccabile. */
    private void menu(Player p, String id, List<Scelta> scelte, java.util.function.Consumer<Scelta> presa) {
        Menu m = new Menu(id, "");
        for (int i = 0; i < scelte.size(); i++) {
            Scelta s = scelte.get(i);
            Component nome = Testo.t(s.nome(), Testo.ORO);
            Component quanti = Testo.t("clicca: ne ricevi " + QUANTI, Testo.VERDE);
            List<Integer> caselle = m.zona("s" + i);
            for (int k = 0; k < caselle.size(); k++) {
                ItemStack icona = k == 4 ? Oggetti.icona("grande_" + s.modello(), nome, quanti) : Oggetti.vuoto(nome, quanti);
                m.metti(caselle.get(k), icona, c -> presa.accept(s));
            }
        }
        m.apri(p);
    }
}
