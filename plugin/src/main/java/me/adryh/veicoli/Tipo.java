package me.adryh.veicoli;

import org.bukkit.configuration.ConfigurationSection;

import java.util.ArrayList;
import java.util.List;

public record Tipo(String id, String nome, String categoria, double prezzo, boolean moto, double kmh,
                   double scatto, boolean sirena, double sterzo, double pivot, double raggioRuota, double[] sedile,
                   double lunghezza, double larghezza, List<Ruota> ruote, List<double[]> passeggeri,
                   String suono, String colore, int marce,
                   double scala, double avanti, boolean ruoteNelModello,
                   String modo, List<Elica> eliche, List<double[]> sterzanti) {

    /** x, y, z = dal centro della scocca (blocchi), asse = x, y o z. */
    public record Elica(double x, double y, double z, String asse) {}

    boolean vola() {
        return modo.equals("aereo") || modo.equals("elicottero");
    }

    boolean barca() {
        return modo.equals("barca");
    }

    boolean bici() {
        return modo.equals("bici");
    }

    /** u = destra, y = alto, f = avanti, in blocchi dal centro dell'auto a terra. */
    public record Ruota(double u, double y, double f, boolean anteriore) {}

    /** km/h massimi consentiti. */
    static final double KMH_LIMITE = 200;

    /** c = voce di veicoli.yml; mie = voce di config.yml (puo' essere null) che sovrascrive velocita e scatto. */
    static Tipo load(String id, ConfigurationSection c, ConfigurationSection mie) {
        List<Ruota> ruote = new ArrayList<>();
        for (Object o : c.getList("ruote")) {
            List<?> l = (List<?>) o;
            ruote.add(new Ruota(num(l, 0), num(l, 1), num(l, 2), (Boolean) l.get(3)));
        }
        List<?> s = c.getList("sedile");
        List<double[]> passeggeri = new ArrayList<>();
        for (Object o : c.getList("passeggeri", List.of())) {
            List<?> l = (List<?>) o;
            passeggeri.add(new double[]{num(l, 0), num(l, 1), num(l, 2)});
        }
        double kmh = mie == null ? c.getDouble("velocita") : mie.getDouble("velocita", c.getDouble("velocita"));
        double scatto = mie == null ? c.getDouble("scatto") : mie.getDouble("scatto", c.getDouble("scatto"));
        kmh = Math.max(10, Math.min(KMH_LIMITE, kmh));
        scatto = Math.max(1, scatto);
        List<Elica> eliche = new ArrayList<>();
        for (Object o : c.getList("eliche", List.of())) {
            List<?> l = (List<?>) o;
            eliche.add(new Elica(num(l, 0), num(l, 1), num(l, 2), (String) l.get(3)));
        }
        List<double[]> sterzanti = new ArrayList<>();
        for (Object o : c.getList("sterzanti", List.of())) {
            List<?> l = (List<?>) o;
            sterzanti.add(new double[]{num(l, 0), num(l, 1), num(l, 2)});
        }
        return new Tipo(id, c.getString("nome"), c.getString("categoria"), c.getDouble("prezzo"),
                c.getBoolean("moto"), kmh, scatto, c.getBoolean("sirena"),
                c.getDouble("sterzo"), c.getDouble("pivot"), c.getDouble("raggio-ruota"),
                new double[]{num(s, 0), num(s, 1), num(s, 2)}, c.getDouble("lunghezza"),
                c.getDouble("larghezza"), List.copyOf(ruote), List.copyOf(passeggeri),
                c.getString("suono", id), c.getString("colore", ""),
                Math.max(1, Math.min(6, c.getInt("marce", 6))),
                c.getDouble("scala", 2), c.getDouble("avanti", 0), c.getBoolean("ruote-nel-modello"),
                c.getString("modo", "terra"), List.copyOf(eliche), List.copyOf(sterzanti));
    }

    private static double num(List<?> l, int i) {
        return ((Number) l.get(i)).doubleValue();
    }

    /** Altezza da controllare sopra il mezzo quando sale. */
    double altezzaTetto() {
        return modo.equals("elicottero") ? 3.2 : 2.6;
    }

    /** true se il meccanico puo' riverniciarlo (le livree ufficiali no). */
    public boolean verniciabile() {
        return !colore.isEmpty();
    }

    /** Interasse. Non dipende dall'ordine delle ruote: se venisse negativo l'auto si ribalterebbe. */
    double passo() {
        double avanti = -1e9, dietro = 1e9;
        for (Ruota r : ruote) {
            avanti = Math.max(avanti, r.f());
            dietro = Math.min(dietro, r.f());
        }
        return Math.max(0.5, avanti - dietro);
    }
}
