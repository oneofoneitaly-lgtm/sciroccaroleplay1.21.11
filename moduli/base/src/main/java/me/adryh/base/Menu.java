package me.adryh.base;

import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.ShadowColor;
import org.bukkit.Bukkit;
import org.bukkit.Sound;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.inventory.ClickType;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.ItemStack;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;

/**
 * Menu con sfondo disegnato dal resource pack: lo sfondo e' un carattere del font rp:gui messo nel titolo.
 * Righe e posizioni stanno in gui.yml, generato insieme alle texture.
 */
public class Menu implements InventoryHolder {
    private static YamlConfiguration layout;

    static void carica() {
        layout = YamlConfiguration.loadConfiguration(new InputStreamReader(
                Menu.class.getResourceAsStream("/gui.yml"), StandardCharsets.UTF_8));
    }

    private final Inventory inventario;
    private final ConfigurationSection forma;
    private final Map<Integer, Consumer<ClickType>> azioni = new HashMap<>();
    private Runnable chiusura;

    public Menu(String id, String titolo) {
        forma = layout.getConfigurationSection(id);
        inventario = Bukkit.createInventory(this, forma.getInt("righe") * 9, sfondo(id, titolo));
    }

    /** Il titolo che disegna lo sfondo di un menu (anche per finestre fatte da altri, come il cestino). */
    public static Component sfondo(String id, String titolo) {
        // lo sfondo HD e' diviso in 4 riquadri: le spaziature del font li rimettono insieme
        char c = (char) layout.getInt(id + ".carattere");
        String riquadri = "\uF808" + c + "\uF80A" + (char) (c + 1) + "\uF80B" + (char) (c + 2) + "\uF80A" + (char) (c + 3) + "\uF809";
        return Component.text()
                .append(Component.text(riquadri)
                        .font(Key.key("rp", "gui")).color(NamedTextColor.WHITE).shadowColor(ShadowColor.none()))
                .append(Component.text(Testo.sc(titolo), NamedTextColor.WHITE))
                .build();
    }

    @Override
    public Inventory getInventory() {
        return inventario;
    }

    /** Caselle di una zona di gui.yml. */
    public List<Integer> zona(String nome) {
        return forma.getIntegerList(nome);
    }

    public int casella(String nome) {
        return zona(nome).get(0);
    }

    public void metti(int casella, ItemStack item) {
        metti(casella, item, null);
    }

    public void metti(int casella, ItemStack item, Consumer<ClickType> azione) {
        inventario.setItem(casella, item);
        if (azione == null) azioni.remove(casella);
        else azioni.put(casella, azione);
    }

    public void pulisci() {
        inventario.clear();
        azioni.clear();
    }

    public void quandoChiude(Runnable r) {
        chiusura = r;
    }

    public void apri(Player p) {
        p.openInventory(inventario);
    }

    void clic(Player p, int casella, ClickType tipo) {
        Consumer<ClickType> a = azioni.get(casella);
        if (a == null) return;
        p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.4f, 1.4f);
        a.accept(tipo);
    }

    void chiuso() {
        if (chiusura != null) chiusura.run();
    }
}
