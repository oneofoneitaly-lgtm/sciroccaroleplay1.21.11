package me.adryh.personaggio;

import me.adryh.base.Domande;
import me.adryh.base.Esposti;
import me.adryh.base.Menu;
import me.adryh.base.Oggetti;
import me.adryh.base.Riquadri;
import me.adryh.base.Scelte;
import me.adryh.base.Testo;
import me.adryh.base.Utensili;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Location;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.block.Block;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.entity.TextDisplay;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerQuitEvent;

import java.io.File;
import java.io.IOException;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Un animale a testa: segue il padrone, ha fame, ha un nome. */
final class Animali implements Listener {
    private record Specie(String id, String nome, double prezzo, Sound verso, boolean vola) {}

    private static final List<Specie> SPECIE = List.of(
            new Specie("pet_cane", "cane", 600, Sound.ENTITY_WOLF_AMBIENT, false),
            new Specie("pet_gatto", "gatto", 500, Sound.ENTITY_CAT_AMBIENT, false),
            new Specie("pet_coniglio", "coniglio", 300, Sound.ENTITY_RABBIT_AMBIENT, false),
            new Specie("pet_pappagallo", "pappagallo", 700, Sound.ENTITY_PARROT_AMBIENT, true));

    private static final class Vivo {
        ItemDisplay corpo;
        TextDisplay nome;
        Location qui;
        int passo;
    }

    private final PersonaggioPlugin plugin;
    private final File file;
    private final YamlConfiguration dati;
    private final Map<UUID, Vivo> vivi = new HashMap<>();
    private int tick;

    Animali(PersonaggioPlugin plugin) {
        this.plugin = plugin;
        file = new File(plugin.getDataFolder(), "animali.yml");
        dati = YamlConfiguration.loadConfiguration(file);
    }

    private void salva() {
        try {
            dati.save(file);
        } catch (IOException e) {
            plugin.getLogger().warning("animali.yml non salvato: " + e.getMessage());
        }
    }

    private static Specie specie(String id) {
        return SPECIE.stream().filter(s -> s.id.equals(id)).findFirst().orElse(null);
    }

    void negozio(Player p) {
        Menu m = new Menu("negozio", "negozio di animali");
        List<Integer> posti = m.zona("elenco");
        int n = 0;
        for (Specie s : SPECIE) {
            m.metti(posti.get(n), Oggetti.icona(s.id, Testo.t(s.nome, NamedTextColor.WHITE),
                    Testo.n(Testo.euro(s.prezzo), Testo.ORO), Testo.t("clicca per adottare", Testo.VERDE)), c -> adotta(p, s));
            n += 2;
        }
        m.metti(posti.get(n), Oggetti.icona("crocchette", Testo.t("crocchette x4", NamedTextColor.WHITE),
                Testo.n(Testo.euro(60), Testo.ORO), Testo.t("destro con l'animale fuori", Testo.GRIGIO)), c -> {
            if (!plugin.base.banca().preleva(p.getUniqueId(), 60)) {
                p.sendMessage(Testo.msg("non hai abbastanza soldi in banca", Testo.ROSSO));
                return;
            }
            p.getInventory().addItem(Utensili.di("crocchette", 4)).values()
                    .forEach(r -> p.getWorld().dropItemNaturally(p.getLocation(), r));
        });
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private void adotta(Player p, Specie s) {
        String k = p.getUniqueId().toString();
        if (dati.isSet(k)) {
            p.sendMessage(Testo.msg("hai gia' un animale", Testo.ROSSO));
            return;
        }
        Scelte.conferma(p, "adotta", s.id, Testo.t("adotti il " + s.nome + "?", Testo.ORO),
                List.of(Testo.n(Testo.euro(s.prezzo), Testo.VERDE)), "adotta", () -> {
                    if (dati.isSet(k)) return;
                    if (!plugin.base.banca().preleva(p.getUniqueId(), s.prezzo)) {
                        p.sendMessage(Testo.msg("non hai abbastanza soldi in banca", Testo.ROSSO));
                        return;
                    }
                    dati.set(k + ".tipo", s.id);
                    dati.set(k + ".nome", s.nome);
                    dati.set(k + ".sazio", 100);
                    dati.set(k + ".fuori", true);
                    salva();
                    p.playSound(p.getLocation(), s.verso, 1f, 1.2f);
                    battezza(p);
                });
    }

    private void battezza(Player p) {
        Domande.chat(p, "Come lo vuoi chiamare?", testo -> {
            String nome = testo.replaceAll("[^\\p{L}0-9 ']", "").trim();
            String k = p.getUniqueId().toString();
            if (!dati.isSet(k) || nome.isEmpty() || nome.length() > 16) {
                p.sendMessage(Testo.msg("nome non valido (massimo 16 lettere)", Testo.ROSSO));
                return;
            }
            dati.set(k + ".nome", nome);
            salva();
            togli(p.getUniqueId());
            p.sendMessage(Testo.msg("si chiama " + nome, Testo.VERDE));
        });
    }

    void menu(Player p) {
        String k = p.getUniqueId().toString();
        Specie s = specie(dati.getString(k + ".tipo"));
        if (s == null) {
            p.sendMessage(Testo.msg("non hai un animale: vai al negozio di animali", Testo.GRIGIO));
            return;
        }
        boolean fuori = dati.getBoolean(k + ".fuori");
        Menu m = new Menu("negozio", dati.getString(k + ".nome", s.nome));
        List<Integer> posti = m.zona("elenco");
        m.metti(posti.get(0), Oggetti.icona(s.id, Testo.t(fuori ? "mandalo a casa" : "chiamalo", Testo.VERDE),
                Testo.t("sazieta' " + dati.getInt(k + ".sazio") + "%", Testo.GRIGIO)), c -> {
            dati.set(k + ".fuori", !fuori);
            salva();
            togli(p.getUniqueId());
            p.closeInventory();
        });
        m.metti(posti.get(2), Oggetti.icona("btn_ok", Testo.t("cambia nome", Testo.AZZURRO)), c -> {
            p.closeInventory();
            battezza(p);
        });
        m.metti(m.casella("chiudi"), Oggetti.icona("btn_x", Testo.t("chiudi", Testo.ROSSO)), c -> p.closeInventory());
        m.apri(p);
    }

    private void togli(UUID u) {
        Vivo v = vivi.remove(u);
        if (v == null) return;
        v.corpo.remove();
        v.nome.remove();
    }

    void chiudi() {
        List.copyOf(vivi.keySet()).forEach(this::togli);
    }

    /** Il punto a terra sotto (o poco sopra) l. */
    private static Location aTerra(Location l, double riferimento) {
        Location q = l.clone();
        q.setY(Math.floor(riferimento) + 1.5);
        for (int i = 0; i < 6; i++) {
            Block b = q.getBlock();
            if (!b.isPassable()) {
                q.setY(b.getBoundingBox().getMaxY());
                return q;
            }
            q.add(0, -1, 0);
        }
        q.setY(riferimento);
        return q;
    }

    void giro() {
        tick += 2;
        for (Player p : plugin.getServer().getOnlinePlayers()) {
            String k = p.getUniqueId().toString();
            Specie s = specie(dati.getString(k + ".tipo"));
            if (s == null) continue;
            // un punto di sazieta' ogni 30 secondi fuori casa
            if (tick % 600 == 0 && dati.getBoolean(k + ".fuori")) {
                dati.set(k + ".sazio", Math.max(0, dati.getInt(k + ".sazio") - 1));
                salva();
            }
            if (!dati.getBoolean(k + ".fuori") || p.isDead() || p.getGameMode() == org.bukkit.GameMode.SPECTATOR) {
                togli(p.getUniqueId());
                continue;
            }
            int sazio = dati.getInt(k + ".sazio");
            String nome = dati.getString(k + ".nome", s.nome);
            Vivo v = vivi.get(p.getUniqueId());
            Location padrone = p.getLocation();
            if (v != null && (!v.corpo.isValid() || !v.nome.isValid() || !v.qui.getWorld().equals(padrone.getWorld())
                    || v.qui.distanceSquared(padrone) > 400)) {
                togli(p.getUniqueId());
                v = null;
            }
            if (v == null) {
                v = new Vivo();
                v.qui = padrone.clone().add(1, 0, 1);
                v.qui.setPitch(0);
                v.corpo = Esposti.modello(v.qui, s.id, 0.7f);
                v.corpo.setTeleportDuration(3);
                v.nome = Esposti.scritta(v.qui.clone().add(0, 0.95, 0), Testo.t(nome, Testo.ORO));
                v.nome.setTeleportDuration(3);
                vivi.put(p.getUniqueId(), v);
            }
            double dx = padrone.getX() - v.qui.getX(), dz = padrone.getZ() - v.qui.getZ(), d = Math.hypot(dx, dz);
            // il pappagallo vola all'altezza della spalla
            double alto = s.vola ? 1.4 + Math.sin(tick / 8.0) * 0.12 : 0;
            boolean muove = d > 1.8;
            // chi ha fame non corre
            if (muove) {
                double passo = Math.min(d - 1.6, sazio < 20 ? 0.18 : d > 6 ? 0.8 : 0.45);
                v.qui.add(dx / d * passo, 0, dz / d * passo);
                v.passo++;
            }
            double terra = aTerra(v.qui, padrone.getY()).getY();
            double y = s.vola ? padrone.getY() + alto : terra + (muove && v.passo % 4 < 2 ? 0.1 : 0);
            v.qui.setY(s.vola ? padrone.getY() : terra);
            Location dove = v.qui.clone();
            dove.setY(y);
            dove.setYaw(0);
            v.corpo.teleport(dove);
            v.corpo.setInterpolationDelay(0);
            v.corpo.setTransformation(Esposti.posa((float) Math.toDegrees(Math.atan2(-dx, dz)), 0.7f));
            v.nome.teleport(dove.clone().add(0, 0.95, 0));
            if (tick % 300 == 0) {
                p.playSound(dove, s.verso, 0.6f, 1.2f);
                if (sazio < 20) p.sendActionBar(Testo.t(nome + " ha fame", Testo.ROSSO));
            }
            if ((tick % 20 == 0)
                    && ("crocchette".equals(Oggetti.tipo(p.getInventory().getItemInMainHand())) || sazio < 25)) {
                Riquadri.mostra(p, Riquadri.Posto.DESTRA, 1500,
                        Riquadri.riga(Riquadri.Icona.ZAMPA, nome, Riquadri.Tinta.GIALLO),
                        Riquadri.riga(Riquadri.Icona.CUORE, "SAZIETA " + sazio + "%",
                                sazio < 25 ? Riquadri.Tinta.ROSSO : sazio < 60 ? Riquadri.Tinta.ARANCIO : Riquadri.Tinta.VERDE));
            }
        }
    }

    @EventHandler
    public void onMangia(org.bukkit.event.player.PlayerInteractEvent e) {
        if (e.getHand() != org.bukkit.inventory.EquipmentSlot.HAND || !e.getAction().isRightClick()
                || !"crocchette".equals(Oggetti.tipo(e.getItem()))) return;
        e.setCancelled(true);
        Player p = e.getPlayer();
        String k = p.getUniqueId().toString();
        Vivo v = vivi.get(p.getUniqueId());
        if (v == null) {
            p.sendMessage(Testo.msg("il tuo animale non e' qui (/animale)", Testo.GRIGIO));
        } else if (dati.getInt(k + ".sazio") >= 95) {
            p.sendMessage(Testo.msg("non ha fame", Testo.GRIGIO));
        } else {
            e.getItem().setAmount(e.getItem().getAmount() - 1);
            dati.set(k + ".sazio", Math.min(100, dati.getInt(k + ".sazio") + 35));
            salva();
            p.getWorld().spawnParticle(Particle.HEART, v.qui.clone().add(0, 0.9, 0), 4, 0.2, 0.2, 0.2, 0);
            p.playSound(v.qui, Sound.ENTITY_GENERIC_EAT, 1f, 1.2f);
        }
    }

    @EventHandler
    public void onEsce(PlayerQuitEvent e) {
        togli(e.getPlayer().getUniqueId());
    }
}
