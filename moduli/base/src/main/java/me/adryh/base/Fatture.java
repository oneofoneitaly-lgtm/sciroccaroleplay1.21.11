package me.adryh.base;

import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.text.event.HoverEvent;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Bukkit;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

import java.io.File;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Fatture e scontrini. La merce arriva solo quando il cliente paga. */
public final class Fatture {
    /** Cosa fare quando una fattura di un certo tipo viene pagata. */
    public interface Gestore {
        /** Consegna la merce e ritorna le righe da stampare sullo scontrino. null = consegna impossibile. */
        List<String> pagata(Fattura f, Player cliente);

        /** Quota dell'importo che va al venditore (il resto va allo Stato). */
        default double quotaVenditore(Fattura f) {
            return 1.0;
        }
    }

    /** Chi incassa al posto del venditore (le aziende). */
    public interface Imprese {
        /** true se ha gia' diviso lui i soldi tra azienda e dipendente. */
        boolean incassa(Fattura f, double quota);

        /** Soldi entrati in un'azienda senza un dipendente (negozi automatici, distributori). */
        void accredita(String lavoro, double euro, String motivo);
    }

    private Imprese imprese;
    private final BasePlugin plugin;
    private final File file;
    private final Map<String, Fattura> aperte = new LinkedHashMap<>();
    private final Map<String, Gestore> gestori = new HashMap<>();
    private final NamespacedKey chiaveId;

    Fatture(BasePlugin plugin) {
        this.plugin = plugin;
        file = new File(plugin.getDataFolder(), "fatture.yml");
        chiaveId = new NamespacedKey(plugin, "fattura");
        YamlConfiguration y = YamlConfiguration.loadConfiguration(file);
        for (String id : y.getKeys(false)) {
            ConfigurationSection c = y.getConfigurationSection(id);
            Map<String, String> dati = new LinkedHashMap<>();
            ConfigurationSection d = c.getConfigurationSection("dati");
            if (d != null) d.getKeys(false).forEach(k -> dati.put(k, d.getString(k)));
            aperte.put(id, new Fattura(id, c.getString("tipo"), UUID.fromString(c.getString("venditore")),
                    UUID.fromString(c.getString("cliente")), c.getString("voce"), c.getDouble("importo"),
                    c.getLong("creata"), dati));
        }
    }

    public void gestore(String tipo, Gestore g) {
        gestori.put(tipo, g);
    }

    public void imprese(Imprese i) {
        imprese = i;
    }

    public void accredita(String lavoro, double euro, String motivo) {
        if (imprese != null) imprese.accredita(lavoro, euro, motivo);
    }

    private void salva() {
        YamlConfiguration y = new YamlConfiguration();
        for (Fattura f : aperte.values()) {
            String k = f.id + ".";
            y.set(k + "tipo", f.tipo);
            y.set(k + "venditore", f.venditore.toString());
            y.set(k + "cliente", f.cliente.toString());
            y.set(k + "voce", f.voce);
            y.set(k + "importo", f.importo);
            y.set(k + "creata", f.creata);
            f.dati.forEach((n, v) -> y.set(k + "dati." + n, v));
        }
        try {
            y.save(file);
        } catch (IOException e) {
            plugin.getLogger().warning("Salvataggio fatture fallito: " + e.getMessage());
        }
    }

    private boolean scaduta(Fattura f) {
        return !f.tipo.equals("multa") && System.currentTimeMillis() - f.creata > plugin.getConfig().getLong("fattura-scade-minuti", 10) * 60_000;
    }

    private static String nome(UUID chi) {
        String n = Bukkit.getOfflinePlayer(chi).getName();
        return n == null ? "?" : n;
    }

    /** Manda la fattura al cliente: messaggio in chat con i pulsanti e il foglio in inventario. */
    public boolean emetti(String tipo, Player venditore, Player cliente, String voce, double importo,
                          Map<String, String> dati) {
        aperte.values().removeIf(this::scaduta);
        if (importo <= 0 || venditore.equals(cliente) || !Scelte.vicini(venditore, cliente)) {
            venditore.sendMessage(Testo.msg("il cliente deve stare entro 10 blocchi", Testo.ROSSO));
            return false;
        }
        String id = UUID.randomUUID().toString().substring(0, 8);
        Fattura f = new Fattura(id, tipo, venditore.getUniqueId(), cliente.getUniqueId(), voce, importo,
                System.currentTimeMillis(), dati);
        aperte.put(id, f);
        salva();
        ItemStack foglio = Oggetti.attrezzo("fattura", Testo.t("fattura da pagare", Testo.ORO), righe(f, List.of(),
                "click destro per pagare"));
        ItemMeta m = foglio.getItemMeta();
        m.getPersistentDataContainer().set(chiaveId, PersistentDataType.STRING, id);
        foglio.setItemMeta(m);
        dai(cliente, foglio);
        avvisa(cliente, f);
        cliente.playSound(cliente.getLocation(), Sound.ITEM_BOOK_PAGE_TURN, 1f, 1f);
        venditore.sendMessage(Testo.msg("fattura inviata a ", Testo.VERDE).append(Testo.n(cliente.getName(), NamedTextColor.WHITE))
                .append(Testo.n("  " + Testo.euro(importo), Testo.ORO)));
        return true;
    }

    private void avvisa(Player cliente, Fattura f) {
        cliente.sendMessage(Testo.msg("hai una fattura da ", NamedTextColor.WHITE)
                .append(Testo.n(nome(f.venditore), Testo.AZZURRO)));
        cliente.sendMessage(Testo.t("  " + f.voce + "  ", Testo.GRIGIO).append(Testo.n(Testo.euro(f.importo), Testo.ORO)));
        Component pulsanti = Component.text("  ")
                .append(Testo.t("[ ✔ paga ]", Testo.VERDE).clickEvent(ClickEvent.runCommand("/fattura paga " + f.id))
                        .hoverEvent(HoverEvent.showText(Testo.t("paga ora", Testo.VERDE))))
                .append(Component.text("   "));
        if (!f.tipo.equals("multa")) {
            pulsanti = pulsanti.append(Testo.t("[ ✖ rifiuta ]", Testo.ROSSO)
                    .clickEvent(ClickEvent.runCommand("/fattura rifiuta " + f.id))
                    .hoverEvent(HoverEvent.showText(Testo.t("rifiuta", Testo.ROSSO))));
        }
        cliente.sendMessage(pulsanti);
    }

    private List<Component> righe(Fattura f, List<String> extra, String fondo) {
        List<Component> r = new ArrayList<>();
        r.add(Testo.t("n. " + f.id + "  " + new SimpleDateFormat("dd/MM/yyyy HH:mm").format(new Date(f.creata)), Testo.GRIGIO));
        r.add(Testo.t("venditore: ", Testo.GRIGIO).append(Testo.n(nome(f.venditore), NamedTextColor.WHITE)));
        r.add(Testo.t("cliente: ", Testo.GRIGIO).append(Testo.n(nome(f.cliente), NamedTextColor.WHITE)));
        r.add(Testo.t(f.voce, NamedTextColor.WHITE));
        for (String s : extra) r.add(Testo.n(s, Testo.AZZURRO));
        r.add(Testo.t("totale: ", Testo.GRIGIO).append(Testo.n(Testo.euro(f.importo), Testo.ORO)));
        r.add(Testo.t(fondo, Testo.VERDE));
        return r;
    }

    /** La fattura nell'oggetto, se esiste ancora. */
    Fattura da(ItemStack foglio) {
        if (foglio == null || !foglio.hasItemMeta()) return null;
        String id = foglio.getItemMeta().getPersistentDataContainer().get(chiaveId, PersistentDataType.STRING);
        return id == null ? null : aperte.get(id);
    }

    Fattura per(String id, Player cliente) {
        Fattura f = aperte.get(id);
        if (f == null || !f.cliente.equals(cliente.getUniqueId())) return null;
        if (scaduta(f)) {
            chiudi(f, cliente);
            return null;
        }
        return f;
    }

    /** Finestra di pagamento. */
    void apri(Player cliente, Fattura f) {
        Scelte.conferma(cliente, "pagamento", "fattura", Testo.t("fattura " + f.id, Testo.ORO),
                righe(f, List.of(), "saldo: " + Testo.euro(plugin.banca().saldo(cliente.getUniqueId()))),
                "paga " + Testo.euro(f.importo), () -> paga(cliente, f.id));
    }

    void paga(Player cliente, String id) {
        Fattura f = per(id, cliente);
        if (f == null) {
            cliente.sendMessage(Testo.msg("fattura inesistente o scaduta", Testo.ROSSO));
            return;
        }
        Gestore g = gestori.get(f.tipo);
        if (g == null) {
            cliente.sendMessage(Testo.msg("questa fattura ora non si puo' pagare", Testo.ROSSO));
            return;
        }
        Banca banca = plugin.banca();
        if (!banca.preleva(cliente.getUniqueId(), f.importo)) {
            cliente.sendMessage(Testo.msg("soldi insufficienti", Testo.ROSSO));
            cliente.playSound(cliente.getLocation(), Sound.ENTITY_VILLAGER_NO, 1f, 1f);
            return;
        }
        chiudi(f, cliente);                       // chiusa prima di consegnare: non si paga due volte
        List<String> extra = g.pagata(f, cliente);
        if (extra == null) {
            banca.versa(cliente.getUniqueId(), f.importo);
            cliente.sendMessage(Testo.msg("consegna non riuscita: sei stato rimborsato", Testo.ROSSO));
            return;
        }
        double quota = f.importo * g.quotaVenditore(f);
        if (quota > 0 && (imprese == null || !imprese.incassa(f, quota))) banca.versa(f.venditore, quota);
        if (f.voce.startsWith("Acqua")) Sete.dai(cliente, 1);
        ItemStack scontrino = scontrino(f, extra);
        dai(cliente, scontrino);
        cliente.sendMessage(Testo.msg("pagamento riuscito: hai lo scontrino", Testo.VERDE));
        cliente.playSound(cliente.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.2f);
        Player v = Bukkit.getPlayer(f.venditore);
        if (v != null && !f.tipo.equals("multa")) {
            dai(v, scontrino.clone());
            v.sendMessage(Testo.msg("pagamento ricevuto da ", Testo.VERDE).append(Testo.n(cliente.getName(), NamedTextColor.WHITE)));
            v.playSound(v.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1.2f);
        }
    }

    /** Scontrino gia' pagato (anche per la benzina). */
    public ItemStack scontrino(Fattura f, List<String> extra) {
        return Oggetti.attrezzo("scontrino", Testo.t("scontrino", NamedTextColor.WHITE), righe(f, extra, "pagato")
                .toArray(Component[]::new));
    }

    /** Scontrino per un incasso diretto, senza fattura (distributore). */
    public void scontrinoDiretto(Player cliente, String esercente, String voce, double importo, List<String> extra) {
        List<Component> r = new ArrayList<>();
        r.add(Testo.t(new SimpleDateFormat("dd/MM/yyyy HH:mm").format(new Date()), Testo.GRIGIO));
        r.add(Testo.t(esercente, NamedTextColor.WHITE));
        r.add(Testo.t(voce, NamedTextColor.WHITE));
        for (String s : extra) r.add(Testo.n(s, Testo.AZZURRO));
        r.add(Testo.t("totale: ", Testo.GRIGIO).append(Testo.n(Testo.euro(importo), Testo.ORO)));
        r.add(Testo.t("pagato", Testo.VERDE));
        dai(cliente, Oggetti.attrezzo("scontrino", Testo.t("scontrino", NamedTextColor.WHITE), r.toArray(Component[]::new)));
    }

    void rifiuta(Player cliente, String id) {
        Fattura f = per(id, cliente);
        if (f == null) return;
        if (f.tipo.equals("multa")) {
            cliente.sendMessage(Testo.msg("una multa non si puo' rifiutare", Testo.ROSSO));
            return;
        }
        chiudi(f, cliente);
        cliente.sendMessage(Testo.msg("fattura rifiutata", Testo.ROSSO));
        Player v = Bukkit.getPlayer(f.venditore);
        if (v != null) v.sendMessage(Testo.msg(cliente.getName() + " ha rifiutato la fattura", Testo.ROSSO));
    }

    /** Toglie la fattura e il suo foglio dall'inventario. */
    private void chiudi(Fattura f, Player cliente) {
        aperte.remove(f.id);
        salva();
        ItemStack[] cose = cliente.getInventory().getContents();
        for (int i = 0; i < cose.length; i++) {
            if (cose[i] == null || !cose[i].hasItemMeta()) continue;
            if (f.id.equals(cose[i].getItemMeta().getPersistentDataContainer().get(chiaveId, PersistentDataType.STRING))) {
                cliente.getInventory().setItem(i, null);
            }
        }
    }

    void ricorda(Player p) {
        aperte.values().stream().filter(f -> f.cliente.equals(p.getUniqueId()) && !scaduta(f)).forEach(f -> avvisa(p, f));
    }

    static void dai(Player p, ItemStack item) {
        p.getInventory().addItem(item).values().forEach(i -> p.getWorld().dropItemNaturally(p.getLocation(), i));
    }
}
