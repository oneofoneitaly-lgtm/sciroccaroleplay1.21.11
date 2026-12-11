package me.adryh.salute;

import me.adryh.base.Testo;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

import java.util.List;

/** I farmaci (modelli 3D rp:farmaco_*) e il termometro. */
enum Farmaco {
    FAZZOLETTI("fazzoletti balsamici", "per il raffreddore."),
    SCIROPPO("sciroppo per la gola", "per il mal di gola."),
    ASPIRINA("aspirina", "per il mal di testa."),
    TACHIPIRINA("tachipirina", "per l'influenza."),
    FERMENTI("fermenti lattici", "per lo stomaco."),
    ANTIBIOTICO("antibiotico", "per le infezioni."),
    BENDA("benda", "ferma il sangue di una ferita."),
    GESSO("gesso e stecche", "per un osso rotto."),
    TERMOMETRO("termometro", "tasto destro su una persona: misura la febbre.");

    final String nome, uso;

    Farmaco(String nome, String uso) {
        this.nome = nome;
        this.uso = uso;
    }

    String id() {
        return name().toLowerCase();
    }

    ItemStack item() {
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", "farmaco_" + id()));
        m.setMaxStackSize(this == TERMOMETRO ? 1 : 16);
        m.displayName(Testo.t(nome, Testo.VERDE));
        m.lore(List.of(Testo.t(uso, Testo.GRIGIO), Testo.t("tasto destro per usarlo", NamedTextColor.DARK_GRAY)));
        m.getPersistentDataContainer().set(new NamespacedKey("rp", "oggetto"), PersistentDataType.STRING, "farmaco_" + id());
        item.setItemMeta(m);
        return item;
    }

    static Farmaco di(String tipo) {
        if (tipo == null || !tipo.startsWith("farmaco_")) return null;
        for (Farmaco f : values()) {
            if (tipo.equals("farmaco_" + f.id())) return f;
        }
        return null;
    }
}
