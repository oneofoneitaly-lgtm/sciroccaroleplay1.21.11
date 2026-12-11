package me.adryh.societa;

import me.adryh.base.Testo;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.title.Title;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** Il prete: messa, benedizioni e offerte per la parrocchia - @Adryh01 */
final class Chiesa {
    private final SocietaPlugin plugin;
    private final Map<UUID, Long> messe = new HashMap<>(), benedizioni = new HashMap<>();

    Chiesa(SocietaPlugin plugin) {
        this.plugin = plugin;
    }

    private boolean prete(Player p) {
        if (plugin.base.fa(p, "prete") || p.hasPermission("scirocca.admin")) return true;
        p.sendMessage(Testo.msg("solo il prete in servizio", Testo.ROSSO));
        return false;
    }

    /** /messa: chi e' entro 30 blocchi sente le campane e riceve la benedizione. */
    void messa(Player p) {
        if (!prete(p)) return;
        long ora = System.currentTimeMillis();
        if (messe.getOrDefault(p.getUniqueId(), 0L) > ora) {
            p.sendMessage(Testo.msg("la messa e' appena finita, aspetta qualche minuto", Testo.ORO));
            return;
        }
        messe.put(p.getUniqueId(), ora + 300_000);
        int fedeli = 0;
        for (Player o : p.getWorld().getNearbyPlayers(p.getLocation(), 30)) {
            o.showTitle(Title.title(Testo.t("santa messa", Testo.ORO), Testo.t("celebra " + p.getName(), NamedTextColor.WHITE)));
            o.playSound(o.getLocation(), Sound.BLOCK_BELL_RESONATE, 1f, 0.9f);
            if (!o.equals(p)) {
                o.addPotionEffect(new PotionEffect(PotionEffectType.REGENERATION, 400, 0));
                fedeli++;
            }
        }
        p.sendMessage(Testo.msg("messa celebrata per " + fedeli + " fedeli", Testo.VERDE));
    }

    void benedici(Player p, String[] a) {
        if (!prete(p)) return;
        Player t = a.length == 1 ? plugin.getServer().getPlayerExact(a[0]) : null;
        if (t == null || !me.adryh.base.Scelte.vicini(p, t)) {
            p.sendMessage(Testo.msg("/benedici <giocatore vicino>", Testo.GRIGIO));
            return;
        }
        long ora = System.currentTimeMillis();
        if (benedizioni.getOrDefault(t.getUniqueId(), 0L) > ora) {
            p.sendMessage(Testo.msg("e' gia' stato benedetto da poco", Testo.ORO));
            return;
        }
        benedizioni.put(t.getUniqueId(), ora + 600_000);
        t.addPotionEffect(new PotionEffect(PotionEffectType.ABSORPTION, 1200, 0));
        t.addPotionEffect(new PotionEffect(PotionEffectType.REGENERATION, 200, 1));
        t.getWorld().spawnParticle(org.bukkit.Particle.END_ROD, t.getLocation().add(0, 1.2, 0), 25, 0.4, 0.7, 0.4, 0.02);
        t.playSound(t.getLocation(), Sound.BLOCK_AMETHYST_BLOCK_CHIME, 1f, 1.1f);
        t.sendMessage(Testo.msg(p.getName() + " ti ha benedetto", Testo.ORO));
        p.sendMessage(Testo.msg(t.getName() + " benedetto", Testo.VERDE));
    }

    /** /offerta <euro>: soldi alla parrocchia, che li usa per i suoi dipendenti. */
    void offerta(Player p, String[] a) {
        double euro;
        try {
            euro = a.length == 1 ? Double.parseDouble(a[0]) : 0;
        } catch (NumberFormatException e) {
            euro = 0;
        }
        if (euro < 1 || euro > 100_000) {
            p.sendMessage(Testo.msg("/offerta <euro>", Testo.GRIGIO));
        } else if (!plugin.base.banca().preleva(p.getUniqueId(), euro)) {
            p.sendMessage(Testo.msg("non hai abbastanza soldi", Testo.ROSSO));
        } else {
            plugin.base.fatture().accredita("prete", euro, "offerta di " + p.getName());
            p.sendMessage(Testo.msg("grazie per l'offerta di " + Testo.euro(euro), Testo.VERDE));
            p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.2f);
        }
    }
}
