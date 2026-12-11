package me.adryh.societa;

import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Riquadri;
import me.adryh.base.Scelte;
import me.adryh.base.Testo;
import me.adryh.base.Utensili;
import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;

import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/** Proposta con l'anello, matrimonio davanti al segretario comunale, divorzio. */
final class Matrimoni implements Listener {
    private static final Map<String, Double> PREZZI = Map.of("anello", 800.0, "fede", 150.0, "bouquet", 40.0);

    private final SocietaPlugin plugin;
    private final YamlConfiguration dati;
    /** chi ha ricevuto la proposta -> chi l'ha fatta. */
    private final Map<UUID, UUID> proposte = new HashMap<>();
    /** coppie in cerimonia: sposo -> altro, e chi ha gia' detto si. */
    private final Map<UUID, UUID> cerimonie = new HashMap<>();
    private final Set<UUID> hannoDettoSi = new HashSet<>();

    Matrimoni(SocietaPlugin plugin) {
        this.plugin = plugin;
        dati = plugin.leggi("matrimoni.yml");
    }

    private void salva() {
        plugin.scrivi(dati, "matrimoni.yml");
    }

    private String coniuge(UUID u) {
        return dati.getString("sposati." + u + ".con");
    }

    private static ItemStack cerca(Player p, String tipo) {
        for (ItemStack i : p.getInventory().getContents()) {
            if (tipo.equals(Oggetti.tipo(i))) return i;
        }
        return null;
    }

    void negozio(Player p) {
        Menu m = new Menu("negozio", "gioielleria");
        List<Integer> posti = m.zona("elenco");
        int n = 0;
        for (String id : new String[]{"anello", "fede", "bouquet"}) {
            double costo = PREZZI.get(id);
            m.metti(posti.get(n), Oggetti.icona(id, Testo.t(Utensili.nome(id), NamedTextColor.WHITE),
                    Testo.n(Testo.euro(costo), Testo.ORO), Testo.t("clicca per comprare", Testo.VERDE)), c -> {
                if (!plugin.base.banca().preleva(p.getUniqueId(), costo)) {
                    p.sendMessage(Testo.msg("non hai abbastanza soldi in banca", Testo.ROSSO));
                    return;
                }
                p.getInventory().addItem(Utensili.di(id, 1)).values()
                        .forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
                p.playSound(p.getLocation(), Sound.BLOCK_AMETHYST_BLOCK_CHIME, 1f, 1.2f);
            });
            n += 2;
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    void proposta(Player p, String[] a) {
        if (a.length == 1 && a[0].equals("accetta")) {
            UUID da = proposte.remove(p.getUniqueId());
            Player t = da == null ? null : plugin.getServer().getPlayer(da);
            if (t == null || !Scelte.vicini(p, t) || coniuge(p.getUniqueId()) != null || coniuge(da) != null
                    || cerca(t, "anello") == null) {
                p.sendMessage(Testo.msg("la proposta non c'e' piu'", Testo.ROSSO));
                return;
            }
            ItemStack anello = cerca(t, "anello");
            anello.setAmount(anello.getAmount() - 1);
            dati.set("fidanzati." + p.getUniqueId(), da.toString());
            dati.set("fidanzati." + da, p.getUniqueId().toString());
            salva();
            cuori(p);
            cuori(t);
            plugin.getServer().sendMessage(Testo.msg(t.getName() + " e " + p.getName() + " si sono fidanzati!", Testo.ORO));
            return;
        }
        Player t = a.length == 1 ? plugin.getServer().getPlayerExact(a[0]) : null;
        if (t == null || t.equals(p) || !Scelte.vicini(p, t)) p.sendMessage(Testo.msg("/proposta <giocatore vicino>", Testo.GRIGIO));
        else if (coniuge(p.getUniqueId()) != null || coniuge(t.getUniqueId()) != null) {
            p.sendMessage(Testo.msg("uno dei due e' gia' sposato", Testo.ROSSO));
        } else if (cerca(p, "anello") == null) p.sendMessage(Testo.msg("ti serve un anello (gioielleria)", Testo.ROSSO));
        else {
            proposte.put(t.getUniqueId(), p.getUniqueId());
            t.sendMessage(Testo.msg(p.getName() + " ti chiede: mi vuoi sposare?  ", Testo.ORO)
                    .append(Testo.t("[si]", Testo.VERDE).clickEvent(ClickEvent.runCommand("/proposta accetta"))));
            p.sendMessage(Testo.msg("hai fatto la proposta...", Testo.AZZURRO));
        }
    }

    void sposa(Player p, String[] a) {
        if (a.length == 1 && a[0].equals("si")) {
            conferma(p);
            return;
        }
        if (!p.hasPermission("scirocca.admin") && !plugin.base.fa(p, "segretario") && !plugin.base.fa(p, "prete")) {
            p.sendMessage(Testo.msg("il matrimonio lo celebra il segretario comunale o il prete", Testo.ROSSO));
            return;
        }
        Player x = a.length == 2 ? plugin.getServer().getPlayerExact(a[0]) : null;
        Player y = a.length == 2 ? plugin.getServer().getPlayerExact(a[1]) : null;
        if (x == null || y == null || x.equals(y)) p.sendMessage(Testo.msg("/sposa <giocatore> <giocatore>", Testo.GRIGIO));
        else if (!Scelte.vicini(p, x) || !Scelte.vicini(p, y)) p.sendMessage(Testo.msg("devono essere qui davanti", Testo.ROSSO));
        else if (!y.getUniqueId().toString().equals(dati.getString("fidanzati." + x.getUniqueId()))) {
            p.sendMessage(Testo.msg("non sono fidanzati tra loro (/proposta)", Testo.ROSSO));
        } else if (cerca(x, "fede") == null || cerca(y, "fede") == null) {
            p.sendMessage(Testo.msg("serve una fede a testa", Testo.ROSSO));
        } else {
            cerimonie.put(x.getUniqueId(), y.getUniqueId());
            cerimonie.put(y.getUniqueId(), x.getUniqueId());
            hannoDettoSi.remove(x.getUniqueId());
            hannoDettoSi.remove(y.getUniqueId());
            for (Player s : new Player[]{x, y}) {
                s.sendMessage(Testo.msg("vuoi sposare " + (s == x ? y : x).getName() + "?  ", Testo.ORO)
                        .append(Testo.t("[si, lo voglio]", Testo.VERDE).clickEvent(ClickEvent.runCommand("/sposa si"))));
            }
        }
    }

    private void conferma(Player p) {
        UUID altro = cerimonie.get(p.getUniqueId());
        if (altro == null) return;
        hannoDettoSi.add(p.getUniqueId());
        p.getWorld().sendMessage(Testo.msg(p.getName() + ": si, lo voglio!", Testo.VERDE));
        Player t = plugin.getServer().getPlayer(altro);
        if (t == null || !hannoDettoSi.contains(altro)) return;
        cerimonie.remove(p.getUniqueId());
        cerimonie.remove(altro);
        hannoDettoSi.remove(p.getUniqueId());
        hannoDettoSi.remove(altro);
        ItemStack f1 = cerca(p, "fede"), f2 = cerca(t, "fede");
        if (f1 == null || f2 == null) return;
        for (Player s : new Player[]{p, t}) {
            Player o = s == p ? t : p;
            dati.set("sposati." + s.getUniqueId() + ".con", o.getUniqueId().toString());
            dati.set("sposati." + s.getUniqueId() + ".nome", o.getName());
            dati.set("fidanzati." + s.getUniqueId(), null);
            cuori(s);
        }
        salva();
        plugin.getServer().sendMessage(Testo.msg("viva gli sposi: " + p.getName() + " e " + t.getName() + "!", Testo.ORO));
        for (Player o : plugin.getServer().getOnlinePlayers()) {
            Riquadri.mostra(o, Riquadri.Posto.CENTRO, 8000,
                    Riquadri.riga(Riquadri.Icona.CUORE, "VIVA GLI SPOSI", Riquadri.Tinta.ROSSO),
                    Riquadri.riga(Riquadri.Icona.CUORE, p.getName() + " + " + t.getName(), Riquadri.Tinta.BIANCO));
            o.playSound(o.getLocation(), Sound.BLOCK_BELL_USE, 0.8f, 1.4f);
        }
    }

    private static void cuori(Player p) {
        p.getWorld().spawnParticle(Particle.HEART, p.getLocation().add(0, 2.1, 0), 8, 0.35, 0.25, 0.35, 0);
    }

    void stato(Player p) {
        String nome = dati.getString("sposati." + p.getUniqueId() + ".nome");
        p.sendMessage(Testo.msg(nome != null ? "sei sposato con " + nome
                : dati.isSet("fidanzati." + p.getUniqueId()) ? "sei fidanzato: andate dal segretario o dal prete"
                : "sei libero", Testo.AZZURRO));
    }

    void divorzio(Player p) {
        String con = coniuge(p.getUniqueId());
        if (con == null) {
            p.sendMessage(Testo.msg("non sei sposato", Testo.ROSSO));
            return;
        }
        double costo = plugin.getConfig().getDouble("matrimoni.divorzio", 500);
        Scelte.conferma(p, "divorzio", "fede", Testo.t("vuoi divorziare?", Testo.ORO),
                List.of(Testo.t("costa " + Testo.euro(costo), Testo.GRIGIO)), "divorzia", () -> {
                    if (!con.equals(coniuge(p.getUniqueId()))) return;
                    if (!plugin.base.banca().preleva(p.getUniqueId(), costo)) {
                        p.sendMessage(Testo.msg("non hai abbastanza soldi", Testo.ROSSO));
                        return;
                    }
                    dati.set("sposati." + p.getUniqueId(), null);
                    dati.set("sposati." + con, null);
                    salva();
                    p.sendMessage(Testo.msg("hai divorziato", Testo.ORO));
                    Player t = plugin.getServer().getPlayer(UUID.fromString(con));
                    if (t != null) t.sendMessage(Testo.msg(p.getName() + " ha chiesto il divorzio", Testo.ORO));
                });
    }

    /** Shift + destro sul proprio coniuge: cuori. */
    @EventHandler
    public void onBacio(PlayerInteractEntityEvent e) {
        Player p = e.getPlayer();
        if (e.getHand() != EquipmentSlot.HAND || !p.isSneaking() || !(e.getRightClicked() instanceof Player t)) return;
        if (t.getUniqueId().toString().equals(coniuge(p.getUniqueId()))) {
            cuori(p);
            cuori(t);
        }
    }

    /** Il bouquet si lancia: lo prende uno a caso li' vicino. */
    @EventHandler
    public void onBouquet(PlayerInteractEvent e) {
        if (e.getHand() != EquipmentSlot.HAND
                || e.getAction() != Action.RIGHT_CLICK_AIR && e.getAction() != Action.RIGHT_CLICK_BLOCK
                || !"bouquet".equals(Oggetti.tipo(e.getItem()))) return;
        e.setCancelled(true);
        Player p = e.getPlayer();
        List<Player> vicini = p.getWorld().getNearbyPlayers(p.getLocation(), 8).stream()
                .filter(o -> !o.equals(p) && o.getInventory().firstEmpty() >= 0).toList();
        if (vicini.isEmpty()) return;
        Player chi = vicini.get(java.util.concurrent.ThreadLocalRandom.current().nextInt(vicini.size()));
        chi.getInventory().addItem(p.getInventory().getItemInMainHand().clone());
        p.getInventory().setItemInMainHand(null);
        p.getWorld().sendMessage(Testo.msg(chi.getName() + " ha preso il bouquet!", Testo.ORO));
        cuori(chi);
    }
}
