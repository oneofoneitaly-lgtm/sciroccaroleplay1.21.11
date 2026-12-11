package me.adryh.salute;

import me.adryh.base.Anagrafe;
import me.adryh.base.BasePlugin;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Stati;
import me.adryh.base.Testo;
import me.adryh.base.Vestiti;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.attribute.Attribute;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemFlag;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.function.Function;

/** Il lavoro del medico: borsa degli attrezzi, visite a tempo, cartella clinica e certificati. */
final class Medico implements Listener {
    private static final int DURATA = 60;           // tre secondi

    private final JavaPlugin plugin;
    private final BasePlugin base = BasePlugin.get();
    private final Function<Player, Malattia> male;
    private final Set<UUID> occupati = new HashSet<>();
    private final Map<UUID, List<String>> cartelle = new HashMap<>();

    Medico(JavaPlugin plugin, Function<Player, Malattia> male) {
        this.plugin = plugin;
        this.male = male;
        plugin.getServer().getPluginManager().registerEvents(this, plugin);
    }

    boolean medico(Player p) {
        return p.hasPermission("scirocca.admin") || base.fa(p, "ambulanza");
    }

    private String nome(Player p) {
        if (Vestiti.coperto(p)) return "anonimo";
        Anagrafe a = plugin.getServer().getServicesManager().load(Anagrafe.class);
        String[] d = a == null ? null : a.dati(p.getUniqueId());
        return d == null ? p.getName() : d[0];
    }

    private static ItemStack attrezzo(String tipo, String modello, String nome, String... righe) {
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta m = item.getItemMeta();
        m.setItemModel(new NamespacedKey("rp", modello));
        m.setMaxStackSize(1);
        m.displayName(Testo.t(nome, Testo.AZZURRO));
        m.lore(Arrays.stream(righe).<Component>map(r -> Testo.t(r, Testo.GRIGIO)).toList());
        m.addItemFlags(ItemFlag.values());
        m.getPersistentDataContainer().set(new NamespacedKey("rp", "oggetto"), PersistentDataType.STRING, tipo);
        item.setItemMeta(m);
        return item;
    }

    void borsa(Player p) {
        Menu m = new Menu("elenco28", "borsa del medico");
        List<Integer> posti = m.zona("elenco");
        List<ItemStack> roba = new ArrayList<>();
        for (Esame e : Esame.values()) {
            if (e != Esame.TERMOMETRO) roba.add(attrezzo(e.tipo(), e.modello, e.nome, "tasto destro su una persona."));
        }
        roba.add(attrezzo("cartella_clinica", "cartella_clinica", "cartella clinica", "tasto destro su una persona:", "referti e certificato."));
        roba.add(Farmaco.TERMOMETRO.item());
        for (int i = 0; i < roba.size() && 7 + i < posti.size(); i++) {
            ItemStack cosa = roba.get(i);
            m.metti(posti.get(7 + i), cosa, c -> {
                boolean ha = Arrays.stream(p.getInventory().getContents()).anyMatch(s -> Oggetti.tipo(cosa).equals(Oggetti.tipo(s)));
                if (ha) p.sendMessage(Testo.msg("ce l'hai gia'", Testo.ROSSO));
                else p.getInventory().addItem(cosa.clone()).values().forEach(r -> p.getWorld().dropItem(p.getLocation(), r));
            });
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    @EventHandler(priority = EventPriority.LOW)
    public void onSu(PlayerInteractEntityEvent e) {
        Player p = e.getPlayer();
        if (e.isCancelled() || e.getHand() != EquipmentSlot.HAND || Stati.legato(p)) return;
        String tipo = Oggetti.tipo(p.getInventory().getItemInMainHand());
        Esame esame = Esame.di(tipo);
        if (esame == null && !"cartella_clinica".equals(tipo)) return;
        if (!(e.getRightClicked() instanceof Player paziente) || paziente.hasMetadata("NPC")) return;
        e.setCancelled(true);
        if (!medico(p)) p.sendMessage(Testo.msg("solo i medici in servizio", Testo.ROSSO));
        else if (esame == null) cartella(p, paziente);
        else inizia(p, paziente, esame);
    }

    /** Il termometro lo puo' usare chiunque ed e' immediato. */
    void termometro(Player chi, Player su) {
        referto(chi, su, Esame.TERMOMETRO);
    }

    private void inizia(Player dottore, Player paziente, Esame esame) {
        if (!occupati.add(dottore.getUniqueId())) return;
        paziente.sendMessage(Testo.msg("il medico ", Testo.GRIGIO).append(Testo.n(nome(dottore), NamedTextColor.WHITE))
                .append(Testo.t(" " + esame.azione + ", stai fermo", Testo.ORO)));
        Location fermo = paziente.getLocation();
        if (esame == Esame.DEFIBRILLATORE) dottore.getWorld().playSound(fermo, Sound.BLOCK_BEACON_POWER_SELECT, 0.8f, 1.8f);
        new org.bukkit.scheduler.BukkitRunnable() {
            int tick;

            @Override
            public void run() {
                boolean ok = dottore.isOnline() && paziente.isOnline() && !paziente.isDead() && !Stati.legato(dottore)
                        && esame.tipo().equals(Oggetti.tipo(dottore.getInventory().getItemInMainHand()))
                        && paziente.getWorld().equals(fermo.getWorld()) && paziente.getLocation().distance(fermo) < 1
                        && dottore.getWorld().equals(fermo.getWorld()) && dottore.getLocation().distance(fermo) < 4;
                if (!ok) {
                    if (dottore.isOnline()) dottore.sendActionBar(Testo.t("visita interrotta", Testo.ROSSO));
                    fine();
                    return;
                }
                tick += 4;
                int pieni = Math.min(20, tick * 20 / DURATA);
                dottore.sendActionBar(Testo.t(esame.nome + " ", NamedTextColor.WHITE)
                        .append(Component.text("▌".repeat(pieni), Testo.VERDE))
                        .append(Component.text("▌".repeat(20 - pieni), NamedTextColor.DARK_GRAY)));
                if (esame == Esame.STETOSCOPIO && tick % 20 == 0) {
                    dottore.playSound(fermo, Sound.BLOCK_NOTE_BLOCK_BASEDRUM, 1f, 0.6f);
                }
                if (tick < DURATA) return;
                fine();
                if (esame == Esame.DEFIBRILLATORE) scarica(dottore, paziente);
                else referto(dottore, paziente, esame);
            }

            private void fine() {
                occupati.remove(dottore.getUniqueId());
                cancel();
            }
        }.runTaskTimer(plugin, 4L, 4L);
    }

    private void referto(Player dottore, Player paziente, Esame esame) {
        Malattia m = male.apply(paziente);
        String trovato = m == null ? null : esame.referto(m);
        dottore.sendMessage(Testo.prefisso().append(Testo.t(esame.nome + " · ", Testo.GRIGIO)).append(Testo.n(nome(paziente), NamedTextColor.WHITE)));
        String riga = trovato == null ? esame.normale : trovato + " - diagnosi: " + m.nome + ", serve " + m.cura.nome;
        dottore.sendMessage(Testo.msg(riga, trovato == null ? Testo.VERDE : Testo.ORO));
        dottore.playSound(dottore.getLocation(), Sound.BLOCK_NOTE_BLOCK_BIT, 1f, trovato == null ? 1.8f : 1f);
        if (dottore != paziente) {
            paziente.sendMessage(Testo.msg(trovato == null ? "il medico: da questo esame risulta tutto a posto"
                    : "il medico: hai " + m.nome + ", ti serve " + m.cura.nome, trovato == null ? Testo.VERDE : Testo.ORO));
        }
        cartelle.computeIfAbsent(paziente.getUniqueId(), k -> new ArrayList<>()).add(esame.nome + ": " + (trovato == null ? esame.normale : trovato));
    }

    private void scarica(Player dottore, Player paziente) {
        if (paziente.getHealth() > 8) {
            dottore.sendMessage(Testo.msg("il battito e' regolare: il defibrillatore non serve", Testo.ROSSO));
            return;
        }
        var massimo = paziente.getAttribute(Attribute.MAX_HEALTH);
        paziente.setHealth(massimo == null ? 20 : massimo.getValue());
        paziente.getWorld().playSound(paziente.getLocation(), Sound.ENTITY_LIGHTNING_BOLT_IMPACT, 0.7f, 2f);
        paziente.getWorld().spawnParticle(Particle.ELECTRIC_SPARK, paziente.getLocation().add(0, 1, 0), 40, .3, .5, .3, 0.2);
        dottore.sendMessage(Testo.msg("carica... scarica! il paziente si e' ripreso", Testo.VERDE));
        paziente.sendMessage(Testo.msg("il medico ti ha rianimato", Testo.VERDE));
    }

    private void cartella(Player dottore, Player paziente) {
        Menu m = new Menu("elenco28", "cartella clinica");
        List<Integer> posti = m.zona("elenco");
        List<String> righe = cartelle.getOrDefault(paziente.getUniqueId(), List.of());
        ItemStack stato = Oggetti.icona("btn_info", Testo.t("battito e ferite", NamedTextColor.WHITE));
        ItemMeta sm = stato.getItemMeta();
        sm.lore(List.of(Testo.t("salute " + Math.round(paziente.getHealth()) + " su 20", paziente.getHealth() <= 8 ? Testo.ROSSO : Testo.VERDE)));
        stato.setItemMeta(sm);
        m.metti(posti.get(2), stato);
        m.metti(posti.get(4), Oggetti.icona("btn_info", Testo.t("rilascia certificato medico", Testo.VERDE)), c -> {
            dottore.closeInventory();
            certificato(dottore, paziente);
        });
        for (int i = 0; i < Math.min(14, righe.size()); i++) {
            ItemStack voce = Oggetti.icona("btn_info", Testo.t("referto", Testo.GRIGIO));
            ItemMeta vm = voce.getItemMeta();
            vm.lore(List.of(Testo.t(righe.get(righe.size() - 1 - i), NamedTextColor.WHITE)));
            voce.setItemMeta(vm);
            m.metti(posti.get(7 + i), voce);
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> dottore.closeInventory());
        m.apri(dottore);
    }

    private void certificato(Player dottore, Player paziente) {
        if (!paziente.isOnline() || !medico(dottore)) return;
        if (male.apply(paziente) != null) {
            dottore.sendMessage(Testo.msg("e' malato: prima va curato", Testo.ROSSO));
            return;
        }
        ItemStack carta = attrezzo("certificato", "certificato", "certificato medico");
        ItemMeta m = carta.getItemMeta();
        m.lore(List.of(Testo.t("paziente: ", Testo.GRIGIO).append(Testo.n(nome(paziente), NamedTextColor.WHITE)),
                Testo.t("idoneo: gode di buona salute", Testo.VERDE),
                Testo.t("data: " + LocalDate.now().format(DateTimeFormatter.ofPattern("dd/MM/yyyy")), Testo.GRIGIO),
                Testo.t("medico: ", Testo.GRIGIO).append(Testo.n(nome(dottore), NamedTextColor.WHITE))));
        carta.setItemMeta(m);
        paziente.getInventory().addItem(carta).values().forEach(r -> paziente.getWorld().dropItem(paziente.getLocation(), r));
        paziente.sendMessage(Testo.msg("hai ricevuto un certificato medico", Testo.VERDE));
        dottore.sendMessage(Testo.msg("certificato rilasciato", Testo.VERDE));
    }
}
