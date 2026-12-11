package me.adryh.salute;

import me.adryh.base.BasePlugin;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Percorso;
import me.adryh.base.Testo;
import me.adryh.tutorial.TutorialPlugin;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Color;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.attribute.Attribute;
import org.bukkit.attribute.AttributeInstance;
import org.bukkit.attribute.AttributeModifier;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Display;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Interaction;
import org.bukkit.entity.Player;
import org.bukkit.entity.TextDisplay;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.entity.EntityDamageEvent;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerItemConsumeEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.EquipmentSlotGroup;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.UUID;

/** Malattie, sintomi, farmaci e bancone della farmacia - @Adryh01 */
public final class SalutePlugin extends JavaPlugin implements Listener {
    private final Random caso = new Random();
    private final Map<UUID, Long> clic = new HashMap<>();
    private final List<Entity> vive = new ArrayList<>();
    private BasePlugin base;
    private TutorialPlugin tutorial;
    private NamespacedKey chiaveMale, chiaveDa, chiaveSintomo, chiaveBanco;
    private File archivio;
    private YamlConfiguration banconi;
    private int secondi;
    private Sangue sangue;
    private Medico medico;
    private Ospedale ospedale;
    private Corpi corpi;

    Ospedale ospedale() {
        return ospedale;
    }

    @Override
    public void onEnable() {
        saveDefaultConfig();
        base = BasePlugin.get();
        tutorial = JavaPlugin.getPlugin(TutorialPlugin.class);
        chiaveMale = new NamespacedKey(this, "male");
        chiaveDa = new NamespacedKey(this, "da");
        chiaveSintomo = new NamespacedKey(this, "sintomo");
        chiaveBanco = new NamespacedKey(this, "banco");
        archivio = new File(getDataFolder(), "farmacie.yml");
        banconi = YamlConfiguration.loadConfiguration(archivio);
        getServer().getPluginManager().registerEvents(this, this);
        sangue = new Sangue(this);
        medico = new Medico(this, this::male);
        ospedale = new Ospedale(this);
        corpi = new Corpi(this);
        getCommand("ospedale").setExecutor(ospedale);
        getCommand("assistenza").setExecutor(corpi);
        getCommand("lootbox").setExecutor(corpi);
        getServer().getScheduler().runTaskTimer(this, this::ogniSecondo, 20L, 20L);
    }

    @Override
    public void onDisable() {
        if (corpi != null) corpi.spegni();
        if (ospedale != null) ospedale.spegni();
        vive.forEach(Entity::remove);
        vive.clear();
        if (sangue != null) sangue.spegni();
    }

    // ------------------------------------------------------------------ stato del malato

    private Malattia male(Player p) {
        String id = p.getPersistentDataContainer().get(chiaveMale, PersistentDataType.STRING);
        return id == null ? null : Malattia.di(id);
    }

    private int minuti(Player p) {
        return p.getPersistentDataContainer().getOrDefault(chiaveDa, PersistentDataType.INTEGER, 0) / 60;
    }

    private void ammala(Player p, Malattia m) {
        guarisci(p);
        p.getPersistentDataContainer().set(chiaveMale, PersistentDataType.STRING, m.id());
        p.getPersistentDataContainer().set(chiaveDa, PersistentDataType.INTEGER, 0);
        p.sendMessage(Testo.msg("non ti senti bene: hai " + m.nome + ". " + m.sintomo, Testo.ORO));
        p.sendMessage(Testo.msg("cura: " + m.cura.nome + " (farmacia o ospedale)", Testo.VERDE));
        p.playSound(p.getLocation(), Sound.ENTITY_VILLAGER_HURT, 0.6f, 0.9f);
    }

    private void guarisci(Player p) {
        p.getPersistentDataContainer().remove(chiaveMale);
        p.getPersistentDataContainer().remove(chiaveDa);
        for (Attribute a : new Attribute[]{Attribute.MOVEMENT_SPEED, Attribute.JUMP_STRENGTH}) {
            AttributeInstance i = p.getAttribute(a);
            if (i != null) i.removeModifier(chiaveSintomo);
        }
    }

    private boolean sano(Player p) {
        return p.getGameMode() == GameMode.SURVIVAL || p.getGameMode() == GameMode.ADVENTURE;
    }

    private void modifica(Player p, Attribute quale, double quanto) {
        AttributeInstance a = p.getAttribute(quale);
        if (a == null) return;
        a.removeModifier(chiaveSintomo);
        a.addTransientModifier(new AttributeModifier(chiaveSintomo, quanto, AttributeModifier.Operation.MULTIPLY_SCALAR_1, EquipmentSlotGroup.ANY));
    }

    private static void effetto(Player p, PotionEffectType tipo, int secondi, int forza) {
        p.addPotionEffect(new PotionEffect(tipo, secondi * 20, forza, true, false, true));
    }

    private void ogniSecondo() {
        secondi++;
        if (secondi % 5 == 0) aggiornaBanconi();
        for (Player p : getServer().getOnlinePlayers()) {
            if (!sano(p) || Percorso.in(p.getUniqueId())) continue;
            Malattia m = male(p);
            if (m == null) {
                if (secondi % 60 == 0) forse(p);
                continue;
            }
            int da = p.getPersistentDataContainer().getOrDefault(chiaveDa, PersistentDataType.INTEGER, 0) + 1;
            p.getPersistentDataContainer().set(chiaveDa, PersistentDataType.INTEGER, da);
            if (m.passa > 0 && da >= m.passa * 60) {
                guarisci(p);
                p.sendMessage(Testo.msg("ti e' passato: stai di nuovo bene", Testo.VERDE));
                continue;
            }
            if (m == Malattia.EMORRAGIA && da >= 600) {
                ammala(p, Malattia.INFEZIONE);
                continue;
            }
            sintomi(p, m, da);
        }
    }

    private void forse(Player p) {
        double contagio = getConfig().getDouble("probabilita-contagio", 0.05);
        for (Player altro : p.getWorld().getPlayers()) {
            Malattia m = altro.equals(p) ? null : male(altro);
            if (m != null && m.contagiosa && altro.getLocation().distanceSquared(p.getLocation()) < 9
                    && caso.nextDouble() < contagio) {
                ammala(p, m);
                return;
            }
        }
        if (caso.nextDouble() < getConfig().getDouble("probabilita-malanno", 0.004)) {
            Malattia[] semplici = {Malattia.RAFFREDDORE, Malattia.INFLUENZA, Malattia.MAL_DI_TESTA, Malattia.MAL_DI_GOLA};
            ammala(p, semplici[caso.nextInt(semplici.length)]);
        }
    }

    private void sintomi(Player p, Malattia m, int da) {
        Location bocca = p.getEyeLocation().add(p.getEyeLocation().getDirection().multiply(0.3)).add(0, -0.15, 0);
        switch (m) {
            case RAFFREDDORE -> {
                if (da % 15 == 0) {
                    p.getWorld().playSound(bocca, Sound.ENTITY_PANDA_SNEEZE, 0.8f, 1.2f);
                    p.getWorld().spawnParticle(Particle.SNEEZE, bocca, 8, .1, .05, .1, 0.02);
                    p.sendActionBar(Testo.t("etciu'!", NamedTextColor.WHITE));
                }
            }
            case INFLUENZA -> {
                modifica(p, Attribute.MOVEMENT_SPEED, -0.2);
                if (da % 20 == 0) {
                    effetto(p, PotionEffectType.HUNGER, 4, 0);
                    p.sendActionBar(Testo.t("hai la febbre...", Testo.ORO));
                }
            }
            case MAL_DI_TESTA -> {
                if (da % 45 == 0) {
                    effetto(p, PotionEffectType.NAUSEA, 6, 0);
                    p.sendActionBar(Testo.t("ti scoppia la testa...", Testo.ORO));
                }
            }
            case MAL_DI_GOLA -> {
                if (da % 18 == 0) {
                    p.getWorld().playSound(bocca, Sound.ENTITY_FOX_SNIFF, 1f, 0.6f);
                    p.sendActionBar(Testo.t("coff coff!", NamedTextColor.WHITE));
                }
            }
            case INTOSSICAZIONE -> {
                effetto(p, PotionEffectType.HUNGER, 3, 1);
                if (da % 30 == 0) effetto(p, PotionEffectType.NAUSEA, 8, 0);
            }
            case EMORRAGIA -> {
                p.getWorld().spawnParticle(Particle.DUST, p.getLocation().add(0, 1, 0), 5, .2, .3, .2,
                        new Particle.DustOptions(Color.fromRGB(150, 10, 10), 0.9f));
                // non uccide: si ferma a tre cuori
                if (da % 15 == 0 && p.getHealth() > 6) p.setHealth(p.getHealth() - 1);
                if (da % 10 == 0) p.sendActionBar(Testo.t("stai perdendo sangue", Testo.ROSSO));
            }
            case INFEZIONE -> {
                modifica(p, Attribute.MOVEMENT_SPEED, -0.25);
                effetto(p, PotionEffectType.WEAKNESS, 3, 0);
                if (da % 20 == 0) p.sendActionBar(Testo.t("la ferita brucia", Testo.ROSSO));
            }
            case FRATTURA -> {
                modifica(p, Attribute.MOVEMENT_SPEED, -0.45);
                modifica(p, Attribute.JUMP_STRENGTH, -0.7);
                if (da % 20 == 0) p.sendActionBar(Testo.t("la gamba ti fa male", Testo.ROSSO));
            }
        }
    }

    // ------------------------------------------------------------------ come ci si ammala

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onDanno(EntityDamageEvent e) {
        if (!(e.getEntity() instanceof Player p) || !sano(p) || Percorso.in(p.getUniqueId()) || male(p) != null) return;
        if (e.getCause() == EntityDamageEvent.DamageCause.FALL) {
            if (e.getFinalDamage() >= 6 && caso.nextDouble() < 0.5) ammala(p, Malattia.FRATTURA);
        } else if (e instanceof EntityDamageByEntityEvent && e.getFinalDamage() >= 5 && caso.nextDouble() < 0.3) {
            ammala(p, Malattia.EMORRAGIA);
        }
    }

    @EventHandler(ignoreCancelled = true)
    public void onMangia(PlayerItemConsumeEvent e) {
        Material c = e.getItem().getType();
        boolean guasto = c == Material.ROTTEN_FLESH || c == Material.CHICKEN || c == Material.SPIDER_EYE
                || c == Material.POISONOUS_POTATO || c == Material.PUFFERFISH;
        if (guasto && male(e.getPlayer()) == null && caso.nextDouble() < 0.6) ammala(e.getPlayer(), Malattia.INTOSSICAZIONE);
    }

    @EventHandler
    public void onMuore(PlayerDeathEvent e) {
        guarisci(e.getPlayer());
    }

    // ------------------------------------------------------------------ farmaci

    private boolean nuovoClic(Player p) {
        long ora = System.currentTimeMillis();
        Long u = clic.get(p.getUniqueId());
        if (u != null && ora - u < 400) return false;
        clic.put(p.getUniqueId(), ora);
        return true;
    }

    private void usa(Player chi, Player su, Farmaco f) {
        if (!nuovoClic(chi)) return;
        if (f == Farmaco.TERMOMETRO) {
            medico.termometro(chi, su);
            return;
        }
        Malattia m = male(su);
        if (m == null || m.cura != f) {
            chi.sendMessage(Testo.msg(m == null ? "non c'e' niente da curare" : "questo non serve: ci vuole " + m.cura.nome, Testo.ROSSO));
            return;
        }
        ItemStack mano = chi.getInventory().getItemInMainHand();
        mano.setAmount(mano.getAmount() - 1);
        guarisci(su);
        su.getWorld().playSound(su.getLocation(), f == Farmaco.BENDA || f == Farmaco.GESSO
                ? Sound.ITEM_ARMOR_EQUIP_LEATHER : Sound.ENTITY_GENERIC_DRINK, 1f, 1.1f);
        su.getWorld().spawnParticle(Particle.HAPPY_VILLAGER, su.getLocation().add(0, 1.2, 0), 14, .4, .5, .4, 0);
        su.sendMessage(Testo.msg(f.nome + ": ora stai bene", Testo.VERDE));
        if (chi != su) chi.sendMessage(Testo.msg("hai curato " + su.getName(), Testo.VERDE));
    }

    @EventHandler(priority = EventPriority.LOW)
    public void onUsa(PlayerInteractEvent e) {
        if (e.getHand() != EquipmentSlot.HAND || (e.getAction() != Action.RIGHT_CLICK_AIR && e.getAction() != Action.RIGHT_CLICK_BLOCK)) return;
        if (me.adryh.base.Stati.legato(e.getPlayer())) return;
        Farmaco f = Farmaco.di(Oggetti.tipo(e.getItem()));
        if (f == null || e.useItemInHand() == org.bukkit.event.Event.Result.DENY) return;
        e.setCancelled(true);
        usa(e.getPlayer(), e.getPlayer(), f);
    }

    @EventHandler(priority = EventPriority.LOW)
    public void onSu(PlayerInteractEntityEvent e) {
        if (e.getHand() != EquipmentSlot.HAND) return;
        if (e.getRightClicked().getPersistentDataContainer().has(chiaveBanco)) {
            e.setCancelled(true);
            negozio(e.getPlayer(), true);
            return;
        }
        Farmaco f = Farmaco.di(Oggetti.tipo(e.getPlayer().getInventory().getItemInMainHand()));
        if (f == null || e.isCancelled() || !(e.getRightClicked() instanceof Player altro)) return;
        e.setCancelled(true);
        usa(e.getPlayer(), altro, f);
    }

    // ------------------------------------------------------------------ farmacia

    /** vende = al bancone si paga; altrimenti e' il magazzino per farmacia e ospedale. */
    private void negozio(Player p, boolean vende) {
        Menu m = new Menu("negozio", vende ? "farmacia" : "magazzino farmaci");
        List<Integer> posti = m.zona("elenco");
        int i = 0;
        for (Farmaco f : Farmaco.values()) {
            double prezzo = vende ? getConfig().getDouble("prezzi." + f.id(), 10) : 0;
            ItemStack mostra = f.item();
            if (vende) {
                var meta = mostra.getItemMeta();
                meta.lore(List.of(Testo.t(f.uso, Testo.GRIGIO), Testo.n(Testo.euro(prezzo), Testo.ORO), Testo.t("clicca per comprare", Testo.VERDE)));
                mostra.setItemMeta(meta);
            }
            m.metti(posti.get(7 + i), mostra, c -> {
                if (vende) {
                    if (!base.banca().preleva(p.getUniqueId(), prezzo)) {
                        p.sendMessage(Testo.msg("non hai abbastanza soldi in banca", Testo.ROSSO));
                        return;
                    }
                    base.fatture().accredita("farmacia", prezzo, f.nome);
                    base.fatture().scontrinoDiretto(p, "farmacia", f.nome, prezzo, List.of());
                }
                p.getInventory().addItem(f.item()).values().forEach(r -> p.getWorld().dropItem(p.getLocation(), r));
                p.playSound(p.getLocation(), Sound.ENTITY_ITEM_PICKUP, 1f, 1.2f);
            });
            i++;
        }
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private void aggiornaBanconi() {
        if (!vive.isEmpty() && vive.stream().allMatch(Entity::isValid)) return;
        vive.forEach(Entity::remove);
        vive.clear();
        for (String id : banconi.getKeys(false)) {
            var mondo = getServer().getWorld(banconi.getString(id + ".mondo", ""));
            if (mondo == null) continue;
            Location l = new Location(mondo, banconi.getDouble(id + ".x"), banconi.getDouble(id + ".y"),
                    banconi.getDouble(id + ".z"), (float) banconi.getDouble(id + ".yaw"), 0);
            if (!mondo.isChunkLoaded(l.getBlockX() >> 4, l.getBlockZ() >> 4)) continue;
            Entity npc = tutorial.personaggio(l, "commesso");
            npc.customName(Component.text("Farmacista", NamedTextColor.WHITE));
            Interaction zona = mondo.spawn(l, Interaction.class, z -> {
                z.setInteractionWidth(1f);
                z.setInteractionHeight(2f);
                z.setResponsive(true);
                z.setPersistent(false);
            });
            for (Entity e : new Entity[]{npc, zona}) e.getPersistentDataContainer().set(chiaveBanco, PersistentDataType.STRING, id);
            TextDisplay t = mondo.spawn(l.clone().add(0, 2.35, 0), TextDisplay.class, d -> {
                d.text(Testo.t("+ farmacia", Testo.VERDE).append(Component.newline()).append(Testo.t("medicine e termometri", NamedTextColor.WHITE)));
                d.setBillboard(Display.Billboard.CENTER);
                d.setPersistent(false);
            });
            vive.add(npc);
            vive.add(zona);
            vive.add(t);
        }
    }

    private void salva() {
        try {
            banconi.save(archivio);
        } catch (IOException e) {
            getLogger().warning("farmacie.yml non salvato: " + e.getMessage());
        }
        vive.forEach(Entity::remove);
        vive.clear();
        aggiornaBanconi();
    }

    // ------------------------------------------------------------------ comandi

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (cmd.getName().equals("malattia")) {
            Player t = a.length >= 2 ? getServer().getPlayerExact(a[1]) : null;
            Malattia m = a.length == 3 ? Malattia.di(a[2]) : null;
            if (t != null && a[0].equalsIgnoreCase("dai") && m != null) ammala(t, m);
            else if (t != null && a[0].equalsIgnoreCase("cura")) {
                guarisci(t);
                t.sendMessage(Testo.msg("ora stai bene", Testo.VERDE));
            } else {
                s.sendMessage(Testo.msg("/malattia dai <giocatore> <malattia> | cura <giocatore>", Testo.GRIGIO));
                s.sendMessage(Testo.n(String.join(", ", java.util.Arrays.stream(Malattia.values()).map(Malattia::id).toList()), NamedTextColor.WHITE));
            }
            return true;
        }
        if (!(s instanceof Player p)) return true;
        if (cmd.getName().equals("medico")) {
            if (medico.medico(p) && !me.adryh.base.Stati.legato(p)) medico.borsa(p);
            else p.sendMessage(Testo.msg("solo i medici in servizio", Testo.ROSSO));
            return true;
        }
        if (cmd.getName().equals("salute")) {
            Malattia m = male(p);
            if (m == null) p.sendMessage(Testo.msg("stai benissimo", Testo.VERDE));
            else p.sendMessage(Testo.msg("hai " + m.nome + ". cura: " + m.cura.nome, Testo.ORO));
            return true;
        }
        if (a.length == 1 && p.hasPermission("scirocca.admin") && a[0].equalsIgnoreCase("piazza")) {
            Location l = p.getLocation();
            String id = "f" + System.currentTimeMillis();
            banconi.set(id + ".mondo", l.getWorld().getName());
            banconi.set(id + ".x", l.getX());
            banconi.set(id + ".y", l.getY());
            banconi.set(id + ".z", l.getZ());
            banconi.set(id + ".yaw", l.getYaw());
            salva();
            p.sendMessage(Testo.msg("bancone della farmacia piazzato", Testo.VERDE));
        } else if (a.length == 1 && p.hasPermission("scirocca.admin") && a[0].equalsIgnoreCase("rimuovi")) {
            boolean tolto = false;
            for (String id : banconi.getKeys(false)) {
                if (p.getWorld().getName().equals(banconi.getString(id + ".mondo")) && p.getLocation().distanceSquared(
                        new Location(p.getWorld(), banconi.getDouble(id + ".x"), banconi.getDouble(id + ".y"), banconi.getDouble(id + ".z"))) < 9) {
                    banconi.set(id, null);
                    tolto = true;
                }
            }
            if (tolto) salva();
            p.sendMessage(Testo.msg(tolto ? "bancone rimosso" : "nessun bancone vicino", tolto ? Testo.VERDE : Testo.ROSSO));
        } else if (p.hasPermission("scirocca.admin") || base.fa(p, "farmacia") || base.fa(p, "ambulanza")) {
            negozio(p, false);
        } else {
            p.sendMessage(Testo.msg("vai al bancone della farmacia", Testo.ROSSO));
        }
        return true;
    }
}
