package me.adryh.veicoli;

import org.bukkit.Color;
import org.bukkit.configuration.file.FileConfiguration;

import java.util.ArrayList;
import java.util.List;

/** Un colore di carrozzeria: nome e RRGGBB. */
public record Colore(String nome, String hex) {
    /** Al massimo 10 colori per veicolo. */
    static final int MASSIMO = 10;

    /** La carrozzeria nel resource pack e' grigio chiaro (236): si compensa per ottenere il colore esatto. */
    public static Color tinta(String hex) {
        Color c = vero(hex);
        return Color.fromRGB(compensa(c.getRed()), compensa(c.getGreen()), compensa(c.getBlue()));
    }

    public static Color vero(String hex) {
        return Color.fromRGB(Integer.parseInt(hex, 16));
    }

    private static int compensa(int canale) {
        return Math.min(255, Math.round(canale * 255f / 236f));
    }

    /** Colori di un veicolo: "colori-veicolo.<id>" se c'e', altrimenti di fabbrica + lista "colori". */
    public static List<Colore> per(Tipo t, FileConfiguration config) {
        List<Colore> out = new ArrayList<>();
        List<String> voci = config.getStringList("colori-veicolo." + t.id());
        if (voci.isEmpty()) {
            out.add(new Colore("Di fabbrica", t.colore()));
            voci = config.getStringList("colori");
        }
        for (String voce : voci) {
            String[] p = voce.split(":", 2);
            if (p.length < 2) continue;
            String hex = p[1].trim().replace("#", "");
            if (hex.matches("[0-9a-fA-F]{6}")) out.add(new Colore(p[0].trim(), hex));
        }
        return out.size() > MASSIMO ? out.subList(0, MASSIMO) : out;
    }
}
