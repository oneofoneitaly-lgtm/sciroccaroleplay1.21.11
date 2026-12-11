package me.adryh.societa;

import me.adryh.base.Anagrafe;
import me.adryh.base.Azioni;
import me.adryh.base.Domande;
import me.adryh.base.Oggetti;
import me.adryh.base.Scelte;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import me.adryh.base.Utensili;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

import java.util.List;

/** Carta d'identita' falsa dal falsario, e il lettore delle forze dell'ordine che la scopre. */
final class Falsi implements Listener {
    private static final List<String> FORZE = List.of("polizia", "carabinieri", "finanza");

    private final SocietaPlugin plugin;
    private final NamespacedKey nome, eta;

    Falsi(SocietaPlugin plugin) {
        this.plugin = plugin;
        nome = new NamespacedKey(plugin, "nome");
        eta = new NamespacedKey(plugin, "eta");
    }

    private boolean forze(Player p) {
        return FORZE.stream().anyMatch(l -> plugin.base.fa(p, l));
    }

    void falsario(Player p) {
        double costo = plugin.getConfig().getDouble("falsi.costo", 1500);
        plugin.tutorial.dialogo(p, "falsario", List.of("Un nome nuovo, eh?", "Costa " + (int) costo + " euro.", "Niente scontrino."), true, si -> {
            if (!si) return;
            Domande.chat(p, "Nome e cognome da scrivere sulla carta?", chi -> {
                String pulito = chi.replaceAll("[^\\p{L} ']", "").trim();
                if (pulito.length() < 5 || pulito.length() > 30 || !pulito.contains(" ")) {
                    p.sendMessage(Testo.msg("servono nome e cognome", Testo.ROSSO));
                    return;
                }
                Domande.chat(p, "Quanti anni?", anni -> {
                    if (!anni.matches("[1-9]\\d")) {
                        p.sendMessage(Testo.msg("scrivi un'eta' in numeri", Testo.ROSSO));
                        return;
                    }
                    if (!plugin.base.banca().preleva(p.getUniqueId(), costo)) {
                        p.sendMessage(Testo.msg("non hai abbastanza soldi", Testo.ROSSO));
                        return;
                    }
                    ItemStack carta = Oggetti.attrezzo("carta_falsa", Testo.t("carta d'identita'", NamedTextColor.WHITE),
                            Testo.t(pulito, Testo.AZZURRO), Testo.t(anni + " anni", Testo.GRIGIO),
                            Testo.t("destro su una persona: la mostri", Testo.GRIGIO));
                    ItemMeta m = carta.getItemMeta();
                    m.getPersistentDataContainer().set(nome, PersistentDataType.STRING, pulito);
                    m.getPersistentDataContainer().set(eta, PersistentDataType.STRING, anni);
                    carta.setItemMeta(m);
                    p.getInventory().addItem(carta).values().forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
                    p.playSound(p.getLocation(), Sound.ITEM_BOOK_PAGE_TURN, 1f, 0.8f);
                });
            });
        });
    }

    void daiLettore(Player p) {
        if (!forze(p)) {
            p.sendMessage(Testo.msg("il lettore e' per le forze dell'ordine in servizio", Testo.ROSSO));
            return;
        }
        p.getInventory().addItem(Utensili.di("lettore_doc", 1)).values()
                .forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
    }

    @EventHandler
    public void onUsa(PlayerInteractEntityEvent e) {
        Player p = e.getPlayer();
        if (e.getHand() != EquipmentSlot.HAND || Stati.legato(p) || !(e.getRightClicked() instanceof Player t)) return;
        ItemStack mano = p.getInventory().getItemInMainHand();
        String tipo = Oggetti.tipo(mano);
        if ("carta_falsa".equals(tipo)) {
            e.setCancelled(true);
            var d = mano.getItemMeta().getPersistentDataContainer();
            t.sendMessage(Testo.msg("carta d'identita': " + d.get(nome, PersistentDataType.STRING) + ", "
                    + d.get(eta, PersistentDataType.STRING) + " anni", Testo.AZZURRO));
            p.sendMessage(Testo.msg("hai mostrato il documento a " + t.getName(), Testo.GRIGIO));
        } else if ("lettore_doc".equals(tipo)) {
            e.setCancelled(true);
            if (!forze(p)) {
                p.sendActionBar(Testo.t("non sei in servizio", Testo.ROSSO));
                return;
            }
            t.sendMessage(Testo.msg(p.getName() + " sta controllando i tuoi documenti", Testo.ORO));
            Azioni.lavora(plugin, p, "controllo", 3, () -> t.isOnline() && Scelte.vicini(p, t), () -> controlla(p, t));
        }
    }

    private void controlla(Player p, Player t) {
        boolean falsa = false;
        for (int i = 0; i < t.getInventory().getSize(); i++) {
            ItemStack c = t.getInventory().getItem(i);
            if (!"carta_falsa".equals(Oggetti.tipo(c))) continue;
            falsa = true;
            String finto = c.getItemMeta().getPersistentDataContainer().get(nome, PersistentDataType.STRING);
            p.sendMessage(Testo.msg("DOCUMENTO FALSO intestato a " + finto, Testo.ROSSO));
            t.getInventory().setItem(i, null);
        }
        Anagrafe anagrafe = plugin.getServer().getServicesManager().load(Anagrafe.class);
        String[] veri = anagrafe == null ? null : anagrafe.dati(t.getUniqueId());
        if (falsa) {
            p.sendMessage(Testo.msg("vero nome: " + (veri == null ? t.getName() : veri[0]) + " (carta sequestrata)", Testo.ORO));
            t.sendMessage(Testo.msg("il documento falso e' stato scoperto e sequestrato", Testo.ROSSO));
            p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_BASS, 1f, 0.6f);
        } else {
            p.sendMessage(Testo.msg("nessun documento falso" + (veri == null ? "" : ": " + veri[0]), Testo.VERDE));
            p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_PLING, 1f, 1.4f);
        }
    }
}
