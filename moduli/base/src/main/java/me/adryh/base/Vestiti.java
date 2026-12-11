package me.adryh.base;

import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.datacomponent.item.Equippable;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.NamespacedKey;
import org.bukkit.attribute.Attribute;
import org.bukkit.attribute.AttributeModifier;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.EquipmentSlotGroup;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;

/** Giubbotto antiproiettile (cuori in piu') e passamontagna (anonimi). */
public final class Vestiti {
    private Vestiti() {}

    public static ItemStack giubbotto() {
        double vita = BasePlugin.get().getConfig().getDouble("giubbotto-vita", 8);
        ItemStack item = Oggetti.attrezzo("giubbotto", Testo.t("giubbotto antiproiettile", Testo.ORO),
                Testo.t("piastre in kevlar e tre tasche.", Testo.GRIGIO),
                Testo.t("finche' lo indossi reggi di piu'.", Testo.GRIGIO),
                Testo.t("+" + (int) (vita / 2) + " cuori", Testo.VERDE),
                Testo.t("tasto destro per indossarlo", NamedTextColor.DARK_GRAY));
        ItemMeta m = item.getItemMeta();
        m.addAttributeModifier(Attribute.MAX_HEALTH, new AttributeModifier(new NamespacedKey("rp", "giubbotto"),
                vita, AttributeModifier.Operation.ADD_NUMBER, EquipmentSlotGroup.CHEST));
        item.setItemMeta(m);
        return indossabile(item, EquipmentSlot.CHEST, "giubbotto");
    }

    public static ItemStack passamontagna() {
        ItemStack item = Oggetti.attrezzo("passamontagna", Testo.t("passamontagna", Testo.ORO),
                Testo.t("copre il volto e il nome.", Testo.GRIGIO),
                Testo.t("in chat risulti anonimo.", Testo.GRIGIO),
                Testo.t("tasto destro per indossarlo", NamedTextColor.DARK_GRAY));
        return indossabile(item, EquipmentSlot.HEAD, "passamontagna");
    }

    private static ItemStack indossabile(ItemStack item, EquipmentSlot posto, String modello) {
        item.setData(DataComponentTypes.EQUIPPABLE, Equippable.equippable(posto)
                .assetId(Key.key("rp", modello)).build());
        return item;
    }

    /** Ha il passamontagna in testa. */
    public static boolean coperto(Player p) {
        return "passamontagna".equals(Oggetti.tipo(p.getInventory().getHelmet()));
    }

    /** /giubbotto [giocatore] e /passamontagna [giocatore] */
    static boolean comando(CommandSender s, String cosa, String[] a) {
        Player t = a.length > 0 ? BasePlugin.get().getServer().getPlayerExact(a[0]) : s instanceof Player p ? p : null;
        if (t == null) {
            s.sendMessage(Testo.msg("/" + cosa + " [giocatore online]", Testo.GRIGIO));
            return true;
        }
        t.getInventory().addItem(cosa.equals("giubbotto") ? giubbotto() : passamontagna())
                .values().forEach(r -> t.getWorld().dropItem(t.getLocation(), r));
        t.sendMessage(Testo.msg("hai ricevuto: " + (cosa.equals("giubbotto") ? "giubbotto antiproiettile" : "passamontagna"), Testo.VERDE));
        return true;
    }
}
