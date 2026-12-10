package me.adryh.meccanico;

import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Testo;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.plugin.Plugin;
import org.bukkit.scheduler.BukkitRunnable;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Random;

/** I quattro minigiochi delle riparazioni. */
final class Minigiochi {
    private final Plugin plugin;
    private final Random caso = new Random();

    Minigiochi(Plugin plugin) {
        this.plugin = plugin;
    }

    void gioca(Player p, String parte, Runnable riuscito) {
        switch (parte) {
            case "motore" -> candele(p, riuscito);
            case "freni" -> freni(p, riuscito);
            case "gomme" -> bulloni(p, riuscito);
            default -> cavi(p, riuscito);
        }
    }

    private static void esci(Menu m, Player p) {
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("lascia perdere", Testo.ROSSO)), c -> p.closeInventory());
    }

    private static void giusto(Player p) {
        p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_PLING, 0.7f, 1.6f);
    }

    private static void sbagliato(Player p) {
        p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_BASS, 0.8f, 0.6f);
    }

    /** Motore: si accende una candela alla volta, va cliccata. 8 volte. */
    private void candele(Player p, Runnable riuscito) {
        Menu m = new Menu("candele", "cambia le candele");
        List<Integer> cilindri = m.zona("cilindri"), progresso = m.zona("progresso");
        int[] stato = {0, caso.nextInt(cilindri.size())};   // fatte, accesa
        Runnable[] disegna = new Runnable[1];
        disegna[0] = () -> {
            for (int i = 0; i < cilindri.size(); i++) {
                boolean accesa = i == stato[1];
                final int n = i;
                m.metti(cilindri.get(i), Oggetti.icona(accesa ? "mg_candela_ko" : "mg_candela",
                        Testo.t(accesa ? "candela bruciata" : "candela", accesa ? Testo.ORO : Testo.GRIGIO)), c -> {
                    if (n == stato[1]) {
                        giusto(p);
                        if (++stato[0] >= progresso.size()) {
                            p.closeInventory();
                            riuscito.run();
                            return;
                        }
                        int prossima = caso.nextInt(cilindri.size() - 1);
                        stato[1] = prossima >= stato[1] ? prossima + 1 : prossima;
                    } else {
                        sbagliato(p);
                        stato[0] = Math.max(0, stato[0] - 1);
                    }
                    disegna[0].run();
                });
            }
            for (int i = 0; i < progresso.size(); i++) {
                m.metti(progresso.get(i), Oggetti.icona(i < stato[0] ? "mg_led_on" : "mg_led", null));
            }
        };
        disegna[0].run();
        esci(m, p);
        m.apri(p);
    }

    /** Freni: la pinza scorre, fermala sul verde. 3 volte. */
    private void freni(Player p, Runnable riuscito) {
        Menu m = new Menu("freni", "regola le pinze");
        List<Integer> barra = m.zona("barra"), progresso = m.zona("progresso");
        int centro = barra.size() / 2;
        int[] stato = {0, 0, 1};       // fatte, cursore, verso
        for (int i = 0; i < barra.size(); i++) {
            m.metti(barra.get(i), Oggetti.icona(i == centro ? "mg_verde" : "mg_barra", null));
        }
        Runnable luci = () -> {
            for (int i = 0; i < progresso.size(); i++) {
                m.metti(progresso.get(i), Oggetti.icona(i < stato[0] ? "mg_led_on" : "mg_led", null));
            }
        };
        for (int s : m.zona("stop")) {
            m.metti(s, Oggetti.vuoto(Testo.t("stop", Testo.ROSSO)), c -> {
                if (stato[1] == centro) {
                    giusto(p);
                    if (++stato[0] >= progresso.size()) {
                        p.closeInventory();
                        riuscito.run();
                        return;
                    }
                } else {
                    sbagliato(p);
                    stato[0] = 0;
                }
                luci.run();
            });
        }
        luci.run();
        esci(m, p);
        m.apri(p);
        new BukkitRunnable() {
            private int t;

            @Override
            public void run() {
                if (!p.isOnline() || p.getOpenInventory().getTopInventory().getHolder() != m) {
                    cancel();
                    return;
                }
                if (++t % Math.max(2, 6 - stato[0] * 2) != 0) return;   // ogni giro e' piu' veloce
                m.metti(barra.get(stato[1]), Oggetti.icona(stato[1] == centro ? "mg_verde" : "mg_barra", null));
                if (stato[1] + stato[2] < 0 || stato[1] + stato[2] >= barra.size()) stato[2] = -stato[2];
                stato[1] += stato[2];
                m.metti(barra.get(stato[1]), Oggetti.icona(stato[1] == centro ? "mg_cursore_ok" : "mg_cursore", null));
            }
        }.runTaskTimer(plugin, 1L, 1L);
    }

    /** Gomme: svita e riavvita i bulloni nell'ordine dei numeri. */
    private void bulloni(Player p, Runnable riuscito) {
        Menu m = new Menu("bulloni", "stringi i bulloni");
        List<Integer> posti = m.zona("bulloni");
        List<Integer> numeri = new ArrayList<>();
        for (int i = 1; i <= posti.size(); i++) numeri.add(i);
        Collections.shuffle(numeri, caso);
        int[] prossimo = {1};
        Runnable[] disegna = new Runnable[1];
        disegna[0] = () -> {
            for (int i = 0; i < posti.size(); i++) {
                int n = numeri.get(i);
                boolean fatto = n < prossimo[0];
                m.metti(posti.get(i), Oggetti.icona(fatto ? "mg_bullone_ok" : "mg_bullone_" + n,
                        Testo.t(fatto ? "stretto" : "bullone " + n, fatto ? Testo.VERDE : NamedTextColor.WHITE)), c -> {
                    if (n == prossimo[0]) {
                        giusto(p);
                        if (++prossimo[0] > posti.size()) {
                            p.closeInventory();
                            riuscito.run();
                            return;
                        }
                    } else if (n > prossimo[0]) {
                        sbagliato(p);
                        prossimo[0] = 1;
                    }
                    disegna[0].run();
                });
            }
        };
        disegna[0].run();
        esci(m, p);
        m.apri(p);
    }

    /** Batteria: collega ogni cavo al morsetto dello stesso colore. */
    private void cavi(Player p, Runnable riuscito) {
        Menu m = new Menu("cavi", "collega la batteria");
        List<Integer> sx = m.zona("sinistra"), dx = m.zona("destra");
        List<String> colori = new ArrayList<>(List.of("rosso", "nero", "giallo", "blu"));
        Collections.shuffle(colori, caso);
        List<String> morsetti = new ArrayList<>(colori);
        Collections.shuffle(morsetti, caso);
        List<String> collegati = new ArrayList<>();
        String[] scelto = {null};
        Runnable[] disegna = new Runnable[1];
        disegna[0] = () -> {
            for (int i = 0; i < colori.size(); i++) {
                String cavo = colori.get(i), morsetto = morsetti.get(i);
                boolean ok = collegati.contains(cavo);
                m.metti(sx.get(i), Oggetti.icona(ok ? "mg_led_on" : "mg_cavo_" + cavo,
                        Testo.t("cavo " + cavo, cavo.equals(scelto[0]) ? Testo.VERDE : NamedTextColor.WHITE)), c -> {
                    if (!collegati.contains(cavo)) scelto[0] = cavo;
                    disegna[0].run();
                });
                boolean preso = collegati.contains(morsetto);
                m.metti(dx.get(i), Oggetti.icona(preso ? "mg_led_on" : "mg_morsetto_" + morsetto,
                        Testo.t("morsetto " + morsetto, NamedTextColor.WHITE)), c -> {
                    if (scelto[0] == null || collegati.contains(morsetto)) return;
                    if (scelto[0].equals(morsetto)) {
                        giusto(p);
                        collegati.add(morsetto);
                        if (collegati.size() == colori.size()) {
                            p.closeInventory();
                            riuscito.run();
                            return;
                        }
                    } else {
                        sbagliato(p);
                        collegati.clear();
                    }
                    scelto[0] = null;
                    disegna[0].run();
                });
            }
        };
        disegna[0].run();
        esci(m, p);
        m.apri(p);
    }
}
