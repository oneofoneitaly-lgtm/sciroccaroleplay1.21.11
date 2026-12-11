package me.adryh.forze;

import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.inventory.ItemFlag;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

import java.util.Arrays;

/** Gli oggetti di servizio, con i modelli 3D del resource pack. */
final class Equipaggiamento {
    private Equipaggiamento() {}

    static ItemStack crea(Material materiale, String tipo, String modello, String nome, String... righe) {
        ItemStack item = new ItemStack(materiale);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", modello));
        m.setMaxStackSize(1);
        m.displayName(Testo.t(nome, Testo.AZZURRO));
        m.lore(Arrays.stream(righe).<Component>map(r -> Testo.t(r, Testo.GRIGIO)).toList());
        m.setUnbreakable(true);
        m.addItemFlags(ItemFlag.values());
        m.getPersistentDataContainer().set(new NamespacedKey("rp", "oggetto"), PersistentDataType.STRING, tipo);
        item.setItemMeta(m);
        return item;
    }

    static ItemStack manette() {
        return crea(Material.PAPER, "manette", "manette", "manette",
                "tasto destro su una persona: ammanetta.", "su un ammanettato: toglie le manette.",
                "sinistro su un ammanettato: scorta.");
    }

    static ItemStack paletta() {
        return crea(Material.PAPER, "paletta", "paletta", "paletta di servizio",
                "tasto destro su una persona:", "controllo e perquisizione.");
    }

    static ItemStack manganello() {
        return crea(Material.STICK, "manganello", "manganello", "manganello",
                "colpisci per rallentare chi scappa.");
    }

    static ItemStack taser() {
        return crea(Material.PAPER, "taser", "taser", "taser",
                "tasto destro: scarica fino a 8 blocchi.", "poi si ricarica per 15 secondi.");
    }

    static ItemStack scudo(String corpo) {
        return crea(Material.SHIELD, "scudo", "scudo_" + corpo, "scudo antisommossa",
                "tieni premuto il destro per ripararti.");
    }

    static ItemStack scudoNero() {
        return crea(Material.SHIELD, "scudo_nero", "scudo_nero", "scudo nero",
                "tieni premuto il destro per ripararti.");
    }

    static ItemStack verbale() {
        return crea(Material.PAPER, "verbale", "verbale", "verbale d'arresto",
                "tasto destro su un ammanettato:", "scegli reato e pena, va in cella.");
    }
}
