package me.adryh.base;

import net.kyori.adventure.text.Component;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.entity.Display;
import org.bukkit.entity.Interaction;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.TextDisplay;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.util.Transformation;
import org.joml.Quaternionf;
import org.joml.Vector3f;

/** Modelli del pack messi nel mondo: oggetto, zona da cliccare e scritta. */
public final class Esposti {
    private Esposti() {}

    public static ItemStack pezzo(String modello) {
        ItemStack i = new ItemStack(Material.PAPER);
        ItemMeta m = i.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", modello));
        i.setItemMeta(m);
        return i;
    }

    /** L'oggetto appoggiato a terra in l, girato verso l.getYaw(); scala 1 = un blocco. */
    public static ItemDisplay modello(Location l, String modello, float scala) {
        Location base = l.clone();
        float yaw = base.getYaw();
        base.setYaw(0);
        base.setPitch(0);
        return base.getWorld().spawn(base, ItemDisplay.class, d -> {
            d.setPersistent(false);
            d.setItemStack(pezzo(modello));
            d.setTransformation(posa(yaw, scala));
        });
    }

    /** Il centro del modello sta mezzo blocco (per la scala) sopra la base. */
    public static Transformation posa(float yaw, float scala) {
        return new Transformation(new Vector3f(0, scala / 2, 0),
                new Quaternionf().rotationY((float) -Math.toRadians(yaw)),
                new Vector3f(scala, scala, scala), new Quaternionf());
    }

    public static Interaction zona(Location l, float largo, float alto) {
        return l.getWorld().spawn(l, Interaction.class, i -> {
            i.setPersistent(false);
            i.setInteractionWidth(largo);
            i.setInteractionHeight(alto);
            i.setResponsive(true);
        });
    }

    public static TextDisplay scritta(Location l, Component testo) {
        return l.getWorld().spawn(l, TextDisplay.class, t -> {
            t.setPersistent(false);
            t.text(testo);
            t.setBillboard(Display.Billboard.CENTER);
        });
    }

    /** "45 M NORD": quanto manca e da che parte. */
    public static String verso(Location da, Location a) {
        if (!da.getWorld().equals(a.getWorld())) return "ALTRO MONDO";
        double dx = a.getX() - da.getX(), dz = a.getZ() - da.getZ();
        String dove = Math.abs(dx) > Math.abs(dz) ? dx > 0 ? "EST" : "OVEST" : dz > 0 ? "SUD" : "NORD";
        return Math.round(Math.hypot(dx, dz)) + " M " + dove;
    }
}
