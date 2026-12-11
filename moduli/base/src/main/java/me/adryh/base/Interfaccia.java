package me.adryh.base;

import io.papermc.paper.event.player.AsyncChatEvent;
import net.kyori.adventure.bossbar.BossBar;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.TextComponent;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.ShadowColor;
import net.kyori.adventure.text.format.TextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Location;
import org.bukkit.World;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.attribute.Attribute;
import org.bukkit.scoreboard.Scoreboard;
import org.bukkit.scoreboard.Team;

import java.io.File;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.text.Normalizer;
import java.time.ZoneId;
import java.time.ZonedDateTime;
import java.time.format.DateTimeFormatter;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;

/**
 * Cosa il giocatore ha sempre sullo schermo: lista TAB col logo, meteo/data/posizione in alto e soldi ai
 * lati della hotbar. Tutto in una sola boss bar: le scritte dei soldi hanno un colore speciale che lo
 * shader del resource pack sposta in basso (tools/interfaccia.py).
 */
final class Interfaccia implements Listener {
    private static final int BIANCO = 0, GRIGIO = 1, VERDE = 2, ORO = 3, AZZURRO = 4;
    private static final int SOLE = 0, PIOGGIA = 1, TEMPORALE = 2, LUNA = 3, DATA = 4, POSIZIONE = 5, CONTANTI = 6, BANCA = 7, LAVORO = 8;
    private static final TextColor[] TINTE = {NamedTextColor.WHITE, Testo.GRIGIO, Testo.VERDE, Testo.ORO, Testo.AZZURRO};
    private static final String[] GIORNI = {"LUN", "MAR", "MER", "GIO", "VEN", "SAB", "DOM"};
    private static final Key FONT_ALTO = Key.key("rp", "barra"), FONT_SOLDI = Key.key("rp", "soldi"),
            FONT_LAVORO = Key.key("rp", "lavoro"), FONT_LOGO = Key.key("rp", "logo"), FONT_TAG = Key.key("rp", "tag"),
            FONT_SETE = Key.key("rp", "sete");
    private static final int SU = 0, GIU = 1, ANGOLO = 2;
    /** una riga di riquadro per font: ognuno e' 17 pixel piu' in basso del precedente. */
    private static final Key[] PANNELLI = {Key.key("rp", "pan_0"), Key.key("rp", "pan_1"), Key.key("rp", "pan_2"),
            Key.key("rp", "pan_3")};
    /** meta' hotbar (91) piu' lo spazio; con qualcosa nella seconda mano a sinistra serve posto per la sua casella. */
    private static final int A_SINISTRA = 91 + 5, SECONDA_MANO = 29, A_DESTRA = 91 + 5;

    private static final TextColor ANONIMO = TextColor.color(0xC9CED8);

    private record Riquadro(int icona, String testo, int tinta) {}

    private final BasePlugin base;
    private final Map<Character, Integer> larghezze = new HashMap<>();
    private final Map<UUID, BossBar> barre = new HashMap<>();
    private final List<String> targhette;
    /** nomi corti per i lavori che non starebbero nel riquadro. */
    private final Map<String, String> brevi = new HashMap<>();
    private final File fileStaff;
    private final YamlConfiguration staff;

    Interfaccia(BasePlugin base) {
        this.base = base;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(
                new InputStreamReader(base.getResource("interfaccia.yml"), StandardCharsets.UTF_8));
        targhette = y.getStringList("targhette");
        ConfigurationSection b = y.getConfigurationSection("brevi");
        if (b != null) for (String k : b.getKeys(false)) brevi.put(k, b.getString(k));
        fileStaff = new File(base.getDataFolder(), "staff.yml");
        staff = YamlConfiguration.loadConfiguration(fileStaff);
        ConfigurationSection s = y.getConfigurationSection("larghezze");
        for (String k : s.getKeys(false)) larghezze.put((char) Integer.parseInt(k), s.getInt(k));
        base.getServer().getScheduler().runTaskTimer(base, this::aggiorna, 20L, 10L);
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onEntra(PlayerJoinEvent e) {
        if (!base.getConfig().getBoolean("messaggi-entrata-uscita", false)) e.joinMessage(null);
        spegniRadar(e.getPlayer());
        base.getServer().getScheduler().runTaskLater(base, () -> {
            if (e.getPlayer().isOnline()) mostra(e.getPlayer());
        }, 40L);
    }

    /** Niente barra che mostra dove sono gli altri giocatori. */
    private static void spegniRadar(Player p) {
        for (Attribute a : new Attribute[]{Attribute.WAYPOINT_TRANSMIT_RANGE, Attribute.WAYPOINT_RECEIVE_RANGE}) {
            var i = p.getAttribute(a);
            if (i != null) i.setBaseValue(0);
        }
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onEsce(PlayerQuitEvent e) {
        if (!base.getConfig().getBoolean("messaggi-entrata-uscita", false)) e.quitMessage(null);
        barre.remove(e.getPlayer().getUniqueId());
        Riquadri.dimentica(e.getPlayer().getUniqueId());
        Team t = squadre().getEntryTeam(e.getPlayer().getName());
        if (t != null && t.getName().startsWith("sc")) t.removeEntry(e.getPlayer().getName());
    }

    /** In chat: targhetta, nome e cognome, sesso, messaggio. Si legge solo da vicino. */
    @EventHandler(ignoreCancelled = true)
    public void onChat(AsyncChatEvent e) {
        Player p = e.getPlayer();
        double raggio = base.getConfig().getDouble("chat.distanza", 10);
        e.viewers().removeIf(a -> a instanceof Player altro && !vicino(p, altro, raggio));
        if (!base.getConfig().getBoolean("tag.chat", true)) return;
        Component testa = intestazione(p);
        e.renderer((da, nome, messaggio, chi) -> Component.text().append(testa)
                .append(Component.text(" » ", Testo.GRIGIO))
                .append(messaggio.colorIfAbsent(NamedTextColor.WHITE)).build());
    }

    /** Targhetta e nome di chi parla; col passamontagna solo "ANONIMO". */
    private Component intestazione(Player p) {
        if (Vestiti.coperto(p)) return Testo.t("anonimo", ANONIMO);
        Team t = squadre().getEntryTeam(p.getName());
        Component targa = t != null && t.getName().startsWith("sc") ? t.prefix() : Component.empty();
        Anagrafe anagrafe = base.getServer().getServicesManager().load(Anagrafe.class);
        String[] dati = anagrafe == null ? null : anagrafe.dati(p.getUniqueId());
        String nick = p.getName();
        Component chiParla = dati == null ? Component.text(nick, NamedTextColor.WHITE)
                : Component.text(dati[0], NamedTextColor.WHITE).hoverEvent(Testo.n(nick, Testo.GRIGIO));
        return Component.text().append(targa).append(chiParla).build();
    }

    private static boolean vicino(Player chi, Player altro, double raggio) {
        return altro.equals(chi) || altro.getWorld().equals(chi.getWorld())
                && altro.getLocation().distanceSquared(chi.getLocation()) <= raggio * raggio;
    }

    /** /urla e /sussurra. */
    boolean comandoVoce(CommandSender s, String comando, String[] a) {
        if (!(s instanceof Player p)) return true;
        boolean urlo = comando.equals("urla");
        if (a.length == 0) {
            p.sendMessage(Testo.msg("/" + comando + " <messaggio>", Testo.GRIGIO));
            return true;
        }
        double raggio = base.getConfig().getDouble(urlo ? "chat.urlo" : "chat.sussurro", urlo ? 20 : 3);
        TextColor colore = urlo ? Testo.ROSSO : ANONIMO;
        Component riga = Component.text().append(intestazione(p))
                .append(Component.text(" "))
                .append(Testo.t(urlo ? "urla" : "sussurra", colore))
                .append(Component.text(" » ", Testo.GRIGIO))
                .append(Component.text(String.join(" ", a), urlo ? NamedTextColor.WHITE : ANONIMO)
                        .decoration(TextDecoration.BOLD, urlo)
                        .decoration(TextDecoration.ITALIC, !urlo)).build();
        for (Player altro : base.getServer().getOnlinePlayers()) {
            if (vicino(p, altro, raggio)) altro.sendMessage(riga);
        }
        base.getServer().getConsoleSender().sendMessage(Component.text("[" + p.getName() + "] ").append(riga));
        return true;
    }

    // ------------------------------------------------------------------ targhette dei lavori

    private Occupazioni occupazioni() {
        return base.getServer().getServicesManager().load(Occupazioni.class);
    }

    private String lavoro(Player p) {
        Occupazioni o = occupazioni();
        return o == null ? "cittadino" : o.lavoro(p.getUniqueId());
    }

    /** /staff <giocatore> <1-4|togli> */
    boolean comandoStaff(CommandSender s, String[] a) {
        Player t = a.length == 2 ? base.getServer().getPlayerExact(a[0]) : null;
        if (t == null || !a[1].matches("[1-4]|togli")) {
            s.sendMessage(Testo.msg("/staff <giocatore online> <1|2|3|4|togli>", Testo.ORO));
            return true;
        }
        staff.set(t.getUniqueId().toString(), a[1].equals("togli") ? null : Integer.parseInt(a[1]));
        try {
            staff.save(fileStaff);
        } catch (IOException e) {
            base.getLogger().warning("staff.yml non salvato: " + e.getMessage());
        }
        etichetta(t);
        String detto = a[1].equals("togli") ? "non e' piu' nello staff" : "ora e' " + a[1] + "STAFF";
        s.sendMessage(Testo.msg(t.getName() + " " + detto, Testo.VERDE));
        if (s != t) t.sendMessage(Testo.msg(a[1].equals("togli") ? "non fai piu' parte dello staff"
                : "ora sei " + a[1] + "STAFF", Testo.AZZURRO));
        return true;
    }

    /** Prima il grado dato con /staff, poi un permesso scirocca.tag.<id> dato apposta, poi il lavoro. */
    private int indiceTag(Player p) {
        int grado = staff.getInt(p.getUniqueId().toString(), 0);
        int dello = grado > 0 ? targhette.indexOf("staff" + grado) : -1;
        if (dello >= 0) return dello;
        for (int i = 0; i < targhette.size(); i++) {
            String perm = "scirocca.tag." + targhette.get(i);
            if (p.isPermissionSet(perm) && p.hasPermission(perm)) return i;
        }
        int i = targhette.indexOf(lavoro(p));
        return i >= 0 ? i : targhette.indexOf("cittadino");
    }

    private Scoreboard squadre() {
        return base.getServer().getScoreboardManager().getMainScoreboard();
    }

    /** La squadra mette la targhetta sopra la testa e nella lista TAB, ordinata per importanza. */
    private void etichetta(Player p) {
        if (!base.getConfig().getBoolean("tag.attivi", true)) return;
        int i = indiceTag(p);
        int peso = Math.max(0, Math.min(9999, base.getConfig().getInt("tag.pesi." + targhette.get(i), 0)));
        // la lista TAB mette in alto chi pesa di piu'; il nome della squadra segue lo stesso ordine
        boolean coperto = Vestiti.coperto(p);
        // davanti a tutto il simbolo del sesso (chi ha il passamontagna non lo mostra)
        Anagrafe anagrafe = base.getServer().getServicesManager().load(Anagrafe.class);
        String[] dati = coperto || anagrafe == null ? null : anagrafe.dati(p.getUniqueId());
        String sesso = dati == null ? "" : "F".equals(dati[1]) ? "f" : "u";
        String nome = String.format("sc%04d%02d%s", 9999 - peso, i, coperto ? "m" : sesso);
        if (p.getPlayerListOrder() != peso) p.setPlayerListOrder(peso);
        Team t = squadre().getTeam(nome);
        if (t == null) {
            t = squadre().registerNewTeam(nome);
        }
        t.setOption(Team.Option.NAME_TAG_VISIBILITY, coperto ? Team.OptionStatus.NEVER : Team.OptionStatus.ALWAYS);
        Component targa = Component.text(String.valueOf((char) (0xE300 + i)), NamedTextColor.WHITE)
                .font(FONT_TAG).shadowColor(ShadowColor.none());
        var prima = Component.text();
        if (!sesso.isEmpty()) {
            prima.append(Component.text(String.valueOf((char) (sesso.equals("f") ? 0xE361 : 0xE360)), NamedTextColor.WHITE)
                    .font(FONT_TAG).shadowColor(ShadowColor.none())).append(Component.space());
        }
        t.prefix(prima.append(targa).append(Component.space()).build());
        if (!t.hasEntry(p.getName())) t.addEntry(p.getName());
    }

    void spegni() {
        for (Team t : squadre().getTeams()) {
            if (t.getName().startsWith("sc")) t.unregister();
        }
        for (Player p : base.getServer().getOnlinePlayers()) {
            BossBar b = barre.remove(p.getUniqueId());
            if (b != null) p.hideBossBar(b);
        }
    }

    private void aggiorna() {
        for (Player p : base.getServer().getOnlinePlayers()) mostra(p);
    }

    private void mostra(Player p) {
        etichetta(p);
        if (base.getConfig().getBoolean("tab.attiva", true)) tab(p);
        if (!base.getConfig().getBoolean("hud.attiva", true) || Percorso.in(p.getUniqueId())) {
            BossBar vecchia = barre.remove(p.getUniqueId());
            if (vecchia != null) p.hideBossBar(vecchia);
            return;
        }
        Component nome = riga(p);
        BossBar b = barre.get(p.getUniqueId());
        if (b == null) {
            // colore rosa: il resource pack rende invisibile la sua barra, restano solo i riquadri
            b = BossBar.bossBar(nome, 0f, BossBar.Color.PINK, BossBar.Overlay.PROGRESS);
            barre.put(p.getUniqueId(), b);
            p.showBossBar(b);
        } else {
            b.name(nome);
        }
    }

    // ------------------------------------------------------------------ TAB

    private String testo(String chiave, String normale) {
        return base.getConfig().getString("tab." + chiave, normale);
    }

    private void tab(Player p) {
        // logo: quattro pezzi affiancati, poi righe vuote per fargli posto
        Component logo = Component.text("\uE200\uF810\uE201\uF810\uE202\uF810\uE203", NamedTextColor.WHITE)
                .font(FONT_LOGO).shadowColor(ShadowColor.none());
        Component testa = Component.text().append(Component.newline()).append(logo)
                .append(Component.text("\n\n\n\n"))
                .append(Testo.t(testo("benvenuto", "Benvenuto su Scirocca Roleplay"), Testo.ORO))
                .append(Component.text(" "))
                .append(Testo.n(p.getName(), NamedTextColor.WHITE))
                .append(Component.text("\n ")).build();
        Component coda = Component.text().append(Component.text(" \n"))
                .append(Testo.t("online ", Testo.GRIGIO))
                .append(Testo.n(base.getServer().getOnlinePlayers().size() + "/" + base.getServer().getMaxPlayers(), Testo.VERDE))
                .append(Component.newline())
                .append(Testo.t("discord ", Testo.AZZURRO))
                .append(Testo.n(testo("discord", "da impostare").replace("https://", ""), NamedTextColor.WHITE))
                .append(Component.newline())
                .append(Testo.t("store ", Testo.ORO))
                .append(Testo.n(testo("store", "da impostare"), NamedTextColor.WHITE))
                .append(Component.text("\n ")).build();
        p.sendPlayerListHeaderAndFooter(testa, coda);
    }

    // ------------------------------------------------------------------ riquadri

    private Component riga(Player p) {
        Location l = p.getLocation();
        World w = l.getWorld();
        ZonedDateTime ora = ZonedDateTime.now(ZoneId.of("Europe/Rome"));
        long tempo = w.getTime();
        boolean notte = tempo >= 13000 && tempo < 23000;
        Riquadro meteo = w.isThundering() ? new Riquadro(TEMPORALE, "TEMPORALE", BIANCO)
                : w.hasStorm() ? new Riquadro(PIOGGIA, "PIOGGIA", BIANCO)
                : new Riquadro(notte ? LUNA : SOLE, "SERENO", BIANCO);
        Riquadro data = new Riquadro(DATA, GIORNI[ora.getDayOfWeek().getValue() - 1] + " "
                + ora.format(DateTimeFormatter.ofPattern("dd/MM  HH:mm")), BIANCO);
        Zone zone = base.getServer().getServicesManager().load(Zone.class);
        String zona = zone == null ? null : zone.nome(l);
        String dove = scrivibile(zona != null ? zona : base.getConfig().getString("hud.fuori-region", "Scirocca"))
                + "  " + verso(l.getYaw());
        Riquadro posizione = new Riquadro(POSIZIONE, dove, BIANCO);

        Riquadro tasca = new Riquadro(CONTANTI, soldi(base.contanti().saldo(p.getUniqueId())), VERDE);
        Riquadro conto = new Riquadro(BANCA, soldi(base.banca().saldo(p.getUniqueId())), AZZURRO);

        // il gioco centra il testo sulla sua larghezza: quella dei tre riquadri in alto
        Riquadro[] alto = {meteo, data, posizione};
        int totale = 3 * (alto.length - 1);
        for (Riquadro q : alto) totale += larghezza(q);
        TextComponent.Builder out = Component.text().shadowColor(ShadowColor.none());
        Penna penna = new Penna(out);
        int x = 0;
        for (Riquadro q : alto) {
            disegna(penna, q, x, SU);
            x += larghezza(q) + 3;
        }
        int centro = totale / 2;
        int sinistra = A_SINISTRA + (p.getInventory().getItemInOffHand().getType().isAir() ? 0 : SECONDA_MANO);
        disegna(penna, conto, centro - sinistra - larghezza(conto), GIU);
        disegna(penna, tasca, centro + A_DESTRA, GIU);

        String mio = lavoro(p);
        Occupazioni o = occupazioni();
        Riquadro mestiere = new Riquadro(LAVORO, mestiere(o == null ? "cittadino" : o.nome(mio), mio),
                o != null && o.inServizio(p.getUniqueId()) ? VERDE : BIANCO);
        disegna(penna, mestiere, centro + 4, ANGOLO);   // lo shader toglie mezzo schermo
        // gocce della sete sopra la fame, vuote a sinistra come la barra del cibo
        if (base.getConfig().getBoolean("sete.attiva", true) && Sete.vive(p)) {
            int sete = base.sete().livello(p);
            for (int i = 0; i < 10; i++) {
                int pieno = Math.max(0, Math.min(2, sete - 2 * i));
                penna.vai(centro + 91 - 9 - 8 * i, FONT_SETE);
                penna.glifo((char) (0xE400 + pieno), 9, FONT_SETE, colore(GIU, BIANCO));
            }
        }
        pannelli(penna, p, centro);
        penna.vai(totale, FONT_ALTO);
        penna.scrivi();
        return out.build();
    }

    /** Ridisegna la boss bar fuori dal giro normale (se c'e' gia'). */
    void ridisegna(Player p) {
        BossBar b = barre.get(p.getUniqueId());
        if (b != null) b.name(riga(p));
    }

    /** I riquadri chiesti dagli altri plugin: il colore dice allo shader in che angolo portarli. */
    private void pannelli(Penna penna, Player p, int centro) {
        for (var voce : Riquadri.di(p.getUniqueId()).entrySet()) {
            Riquadri.Posto posto = voce.getKey();
            int riga = 0;
            for (Riquadri.Riga r : voce.getValue().righe()) {
                if (riga >= PANNELLI.length) break;
                Riquadro q = new Riquadro(9 + r.icona().ordinal(), scrivibile(r.testo()), r.tinta().ordinal());
                int largo = larghezza(q);
                int x = switch (posto) {
                    case SINISTRA, ALTO_SINISTRA, BASSO_SINISTRA -> centro + 6;
                    case ALTO_DESTRA, DESTRA -> centro - 6 - largo;
                    case CENTRO -> centro - largo / 2;
                };
                Key font = PANNELLI[riga++];
                int g = 250 - posto.ordinal();
                // indici delle tinte dello shader: bianco, grigio, verde, rosso, arancio, giallo, azzurro
                TextColor sfondo = TextColor.color(253, g, 0), tinta = TextColor.color(253, g, q.tinta());
                penna.vai(x, font);
                penna.glifo('\uE100', 3, font, sfondo);
                for (int resto = largo - 6, k = 7; k >= 0; k--) {
                    while (resto >= 1 << k) {
                        penna.glifo((char) (0xE110 + k), 1 << k, font, sfondo);
                        resto -= 1 << k;
                    }
                }
                penna.glifo('\uE101', 3, font, sfondo);
                penna.vai(x + 3, font);
                penna.glifo((char) (0xE120 + q.icona()), 11, font, sfondo);
                penna.vai(x + 18, font);
                for (char c : q.testo().toCharArray()) penna.metti(c, larghezze.getOrDefault(c, 0), font, tinta);
            }
        }
    }

    /** Il nome del lavoro, abbreviato se e' lungo. */
    private String mestiere(String nome, String id) {
        String t = scrivibile(nome);
        if (t.length() <= 12) return t;
        String corto = brevi.get(id);
        return corto != null ? corto : t.substring(0, 11).trim() + ".";
    }

    /** Grado dato con /staff (0 se non e' dello staff). */
    int grado(Player p) {
        return staff.getInt(p.getUniqueId().toString(), 0);
    }

    private static String soldi(double euro) {
        return String.format(Locale.ITALIAN, "%,d €", (long) Math.floor(euro));
    }

    private static String verso(float yaw) {
        String[] versi = {"SUD", "OVEST", "NORD", "EST"};
        return versi[Math.floorMod(Math.round(yaw / 90f), 4)];
    }

    /** Solo i caratteri che il font ha: maiuscole, senza accenti. */
    private String scrivibile(String t) {
        String piano = Normalizer.normalize(t.toUpperCase(Locale.ITALIAN), Normalizer.Form.NFD);
        StringBuilder out = new StringBuilder();
        for (char c : piano.toCharArray()) {
            if (larghezze.containsKey(c)) out.append(c);
        }
        return out.toString();
    }

    private int larghezzaTesto(String t) {
        int n = 0;
        for (char c : t.toCharArray()) n += larghezze.getOrDefault(c, 0);
        return n;
    }

    /** bordo, icona, spazio, testo, bordo (come la HUD dei veicoli). */
    private int larghezza(Riquadro q) {
        return 22 + larghezzaTesto(q.testo()) - 1;
    }

    private void disegna(Penna penna, Riquadro q, int x, int dove) {
        Key font = dove == SU ? FONT_ALTO : dove == GIU ? FONT_SOLDI : FONT_LAVORO;
        int lungo = larghezza(q);
        TextColor sfondo = dove == SU ? NamedTextColor.WHITE : colore(dove, BIANCO);
        penna.vai(x, font);
        penna.glifo('\uE100', 3, font, sfondo);
        for (int resto = lungo - 6, k = 7; k >= 0; k--) {
            while (resto >= 1 << k) {
                penna.glifo((char) (0xE110 + k), 1 << k, font, sfondo);
                resto -= 1 << k;
            }
        }
        penna.glifo('\uE101', 3, font, sfondo);
        penna.vai(x + 3, font);
        penna.glifo((char) (0xE120 + q.icona()), 11, font, sfondo);
        penna.vai(x + 18, font);
        TextColor tinta = dove == SU ? TINTE[q.tinta()] : colore(dove, q.tinta());
        for (char c : q.testo().toCharArray()) penna.metti(c, larghezze.getOrDefault(c, 0), font, tinta);
    }

    /** (253, 253, n) per lo shader: porta in basso, tinta n. (253, 252, n): in basso a sinistra. */
    private static TextColor colore(int dove, int tinta) {
        // indici delle tinte dello shader: bianco, grigio, verde, giallo, azzurro
        int[] shader = {0, 1, 2, 5, 6};
        return TextColor.color(253, dove == GIU ? 253 : 252, shader[tinta]);
    }

    /** Scrive glifi spostando il cursore con gli spazi del font. */
    private static final class Penna {
        private final TextComponent.Builder out;
        private final StringBuilder buffer = new StringBuilder();
        private Key font = FONT_ALTO;
        private TextColor colore = NamedTextColor.WHITE;
        private int cursore;

        private Penna(TextComponent.Builder out) {
            this.out = out;
        }

        private void stile(Key f, TextColor c) {
            if (f.equals(font) && c.equals(colore)) return;
            scrivi();
            font = f;
            colore = c;
        }

        void vai(int x, Key f) {
            stile(f, colore);
            int d = x - cursore, da = d < 0 ? 0xF810 : 0xF800;
            for (int resto = Math.abs(d), k = 7; k >= 0; k--) {
                while (resto >= 1 << k) {
                    buffer.append((char) (da + k));
                    resto -= 1 << k;
                }
            }
            cursore = x;
        }

        void metti(char c, int avanti, Key f, TextColor col) {
            stile(f, col);
            buffer.append(c);
            cursore += avanti;
        }

        /** Un glifo largo "largo": il gioco avanza di 1 pixel in piu', che si recupera. */
        void glifo(char c, int largo, Key f, TextColor col) {
            metti(c, largo, f, col);
            buffer.append((char) 0xF810);
        }

        void scrivi() {
            if (buffer.isEmpty()) return;
            out.append(Component.text(buffer.toString()).font(font).color(colore));
            buffer.setLength(0);
        }
    }
}
