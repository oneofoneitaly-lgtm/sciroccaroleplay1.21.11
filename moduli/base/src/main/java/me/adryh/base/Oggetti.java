package me.adryh.base;

import net.kyori.adventure.text.Component;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.OfflinePlayer;
import org.bukkit.inventory.ItemFlag;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.inventory.meta.SkullMeta;
import org.bukkit.persistence.PersistentDataType;

import java.util.List;

/** Oggetti con i modelli del resource pack (namespace "rp"). */
public final class Oggetti {
    /** Che attrezzo e' un oggetto (pos, diagnosi, pistola, fattura, scontrino). */
    private static final NamespacedKey TIPO = new NamespacedKey("rp", "oggetto");

    private Oggetti() {}

    /** La cartina resta sempre al proprietario: non si ruba e non finisce nel corpo. */
    public static boolean intoccabile(ItemStack i) {
        return i != null && i.hasItemMeta() && i.getItemMeta().getPersistentDataContainer().getKeys().stream()
                .anyMatch(k -> k.getKey().equals("mappa"));
    }

    public static ItemStack icona(String modello, Component nome, Component... righe) {
        return icona(modello, nome, List.of(righe));
    }

    public static ItemStack icona(String modello, Component nome, List<Component> righe) {
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(NamespacedKey.fromString(modello.contains(":") ? modello : "rp:" + modello));
        m.setMaxStackSize(1);
        if (nome == null) m.setHideTooltip(true);
        else m.displayName(nome);
        m.lore(righe);
        m.addItemFlags(ItemFlag.values());
        item.setItemMeta(m);
        return item;
    }

    /** Casella trasparente: rende cliccabile una zona disegnata nello sfondo. */
    public static ItemStack vuoto(Component nome, Component... righe) {
        return icona("vuoto", nome, righe);
    }

    public static ItemStack testa(OfflinePlayer p, Component nome, Component... righe) {
        ItemStack item = new ItemStack(Material.PLAYER_HEAD);
        SkullMeta m = (SkullMeta) item.getItemMeta();
        m.setOwningPlayer(p);
        m.displayName(nome);
        m.lore(List.of(righe));
        item.setItemMeta(m);
        return item;
    }

    /** Attrezzo da tenere in mano, riconoscibile con {@link #tipo}. */
    public static ItemStack attrezzo(String tipo, Component nome, Component... righe) {
        return attrezzo(tipo, nome, List.of(righe));
    }

    public static ItemStack attrezzo(String tipo, Component nome, List<Component> righe) {
        ItemStack item = icona(tipo, nome, righe);
        ItemMeta m = item.getItemMeta();
        m.getPersistentDataContainer().set(TIPO, PersistentDataType.STRING, tipo);
        item.setItemMeta(m);
        return item;
    }

    public static String tipo(ItemStack item) {
        if (item == null || !item.hasItemMeta()) return null;
        return item.getItemMeta().getPersistentDataContainer().get(TIPO, PersistentDataType.STRING);
    }
}
