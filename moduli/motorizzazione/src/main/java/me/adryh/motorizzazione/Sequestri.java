package me.adryh.motorizzazione;

import me.adryh.base.Oggetti;
import me.adryh.base.Riquadri;
import me.adryh.base.Testo;
import me.adryh.base.Utensili;
import me.adryh.veicoli.Veicolo;
import me.adryh.veicoli.VeicoloClickEvent;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Location;
import org.bukkit.Sound;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Sequestro dei veicoli, deposito e carro attrezzi. */
final class Sequestri implements Listener {
    private static final List<String> FORZE = List.of("polizia", "carabinieri", "finanza");
    private static final String MOTIVO = "veicolo sotto sequestro: vai al deposito";

    private final MotorizzazionePlugin plugin;
    /** chi traina -> veicolo agganciato. */
    private final Map<UUID, UUID> traini = new HashMap<>();

    Sequestri(MotorizzazionePlugin plugin) {
        this.plugin = plugin;
        ConfigurationSection s = plugin.dati.getConfigurationSection("sequestri");
        if (s != null) for (String id : s.getKeys(false)) plugin.veicoli.blocca(UUID.fromString(id), MOTIVO);
    }

    private boolean forze(Player p) {
        return FORZE.stream().anyMatch(l -> plugin.base.fa(p, l));
    }

    void sequestra(Player p) {
        if (!forze(p) && !p.hasPermission("scirocca.admin")) {
            p.sendMessage(Testo.msg("solo le forze dell'ordine in servizio", Testo.ROSSO));
            return;
        }
        Veicolo v = plugin.veicoli.piuVicino(p, 6);
        if (v == null || !v.servizio().isEmpty()) {
            p.sendMessage(Testo.msg("nessun veicolo privato qui vicino", Testo.ROSSO));
            return;
        }
        if (v.guidatore() != null) {
            p.sendMessage(Testo.msg("prima fai scendere chi guida", Testo.ROSSO));
            return;
        }
        traini.values().remove(v.id());
        if (!plugin.veicoli.ritira(v)) return;
        plugin.veicoli.blocca(v.id(), MOTIVO);
        plugin.dati.set("sequestri." + v.id() + ".agente", p.getName());
        plugin.salva();
        p.sendMessage(Testo.msg("veicolo " + v.targa() + " sequestrato", Testo.VERDE));
        Player padrone = plugin.getServer().getPlayer(v.proprietario());
        if (padrone != null) padrone.sendMessage(Testo.msg("il tuo " + v.tipo().nome() + " (" + v.targa() + ") e' stato sequestrato", Testo.ROSSO));
    }

    void deposito(Player p) {
        if ((forze(p) || plugin.base.fa(p, "meccanico"))
                && p.getInventory().all(org.bukkit.Material.PAPER).values().stream().noneMatch(i -> "gancio_traino".equals(Oggetti.tipo(i)))) {
            p.getInventory().addItem(Utensili.di("gancio_traino", 1)).values()
                    .forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
            p.sendMessage(Testo.msg("ecco il gancio da traino: destro su un veicolo fermo", Testo.AZZURRO));
        }
        double costo = plugin.getConfig().getDouble("deposito.riscatto", 400);
        if (plugin.veicoli.di(p.getUniqueId()).stream().noneMatch(v -> plugin.dati.isSet("sequestri." + v.id()))) {
            p.sendMessage(Testo.msg("non hai veicoli sequestrati", Testo.GRIGIO));
            return;
        }
        plugin.elenco(p, "deposito", v -> plugin.dati.isSet("sequestri." + v.id()) ? Oggetti.icona("ganascia",
                        Testo.t(v.tipo().nome() + " " + v.targa(), NamedTextColor.WHITE),
                        Testo.t("riscatto " + Testo.euro(costo), Testo.VERDE)) : null,
                (v, clic) -> {
                    p.closeInventory();
                    if (!plugin.dati.isSet("sequestri." + v.id())) return;
                    if (!plugin.base.banca().preleva(p.getUniqueId(), costo)) {
                        p.sendMessage(Testo.msg("non hai abbastanza soldi", Testo.ROSSO));
                        return;
                    }
                    plugin.dati.set("sequestri." + v.id(), null);
                    plugin.salva();
                    plugin.veicoli.sblocca(v.id());
                    p.sendMessage(Testo.msg("veicolo dissequestrato: lo trovi in /garage", Testo.VERDE));
                });
    }

    private void sgancia(UUID chi) {
        if (traini.remove(chi) == null) return;
        plugin.veicoli.salva();
        Player p = plugin.getServer().getPlayer(chi);
        if (p == null) return;
        Riquadri.togli(p, Riquadri.Posto.ALTO_DESTRA);
        p.playSound(p.getLocation(), Sound.BLOCK_CHAIN_BREAK, 1f, 1f);
        p.sendMessage(Testo.msg("veicolo sganciato", Testo.GRIGIO));
    }

    @EventHandler(priority = EventPriority.LOW, ignoreCancelled = true)
    public void onAggancia(VeicoloClickEvent e) {
        Player p = e.getPlayer();
        if (!"gancio_traino".equals(Oggetti.tipo(p.getInventory().getItemInMainHand()))) return;
        e.setCancelled(true);
        if (traini.containsKey(p.getUniqueId())) {
            sgancia(p.getUniqueId());
        } else if (!forze(p) && !plugin.base.fa(p, "meccanico")) {
            p.sendMessage(Testo.msg("serve un meccanico o le forze dell'ordine in servizio", Testo.ROSSO));
        } else if (!e.veicolo().parcheggiato() || traini.containsValue(e.veicolo().id())) {
            p.sendMessage(Testo.msg("il veicolo dev'essere fermo e libero", Testo.ROSSO));
        } else {
            traini.put(p.getUniqueId(), e.veicolo().id());
            p.playSound(p.getLocation(), Sound.ITEM_LEAD_TIED, 1f, 0.8f);
            p.sendMessage(Testo.msg("agganciato: sali sul tuo mezzo e parti. destro con il gancio per sganciare", Testo.AZZURRO));
        }
    }

    void traino() {
        for (Map.Entry<UUID, UUID> x : List.copyOf(traini.entrySet())) {
            Player p = plugin.getServer().getPlayer(x.getKey());
            Veicolo v = plugin.veicoli.daId(x.getValue());
            if (p == null || v == null || !v.fuori() || v.guidatore() != null) {
                sgancia(x.getKey());
                continue;
            }
            Veicolo mio = p.getVehicle() == null ? null : plugin.veicoli.daEntita(p.getVehicle());
            if (mio != null && mio.id().equals(v.id())) {
                sgancia(x.getKey());
                continue;
            }
            Location testa = mio == null || mio.posizioneMondo() == null ? p.getLocation() : mio.posizioneMondo();
            double distanza = v.tipo().lunghezza() / 2 + (mio == null ? 2 : mio.tipo().lunghezza() / 2 + 0.6);
            Location attuale = v.posizioneMondo();
            // da fermi non si sposta niente
            if (attuale != null && attuale.getWorld().equals(testa.getWorld())
                    && Math.abs(attuale.distance(testa) - distanza) > 0.4) {
                double r = Math.toRadians(testa.getYaw());
                Location dietro = testa.clone().add(Math.sin(r) * distanza, 0, -Math.cos(r) * distanza);
                dietro.setPitch(0);
                v.sposta(dietro);
            } else if (attuale != null && !attuale.getWorld().equals(testa.getWorld())) {
                sgancia(x.getKey());
                continue;
            }
            Riquadri.mostra(p, Riquadri.Posto.ALTO_DESTRA, 1200,
                    Riquadri.riga(Riquadri.Icona.GANCIO, "STAI TRAINANDO", Riquadri.Tinta.GIALLO),
                    Riquadri.riga(Riquadri.Icona.GANCIO, v.tipo().nome() + " " + v.targa(), Riquadri.Tinta.BIANCO));
        }
    }
}
