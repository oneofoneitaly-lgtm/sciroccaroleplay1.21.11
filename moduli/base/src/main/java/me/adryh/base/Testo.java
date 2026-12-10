package me.adryh.base;

import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextColor;
import net.kyori.adventure.text.format.TextDecoration;

import java.util.Locale;

/** Scritte del server in maiuscoletto. */
public final class Testo {
    private static final String NORMALI = "abcdefghijklmnopqrstuvwxyz";
    private static final String PICCOLE = "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘꞯʀꜱᴛᴜᴠᴡxʏᴢ";

    public static final TextColor ORO = TextColor.color(0xFFD23F), VERDE = TextColor.color(0x62DE86),
            ROSSO = TextColor.color(0xFF5C5F), AZZURRO = TextColor.color(0x3FC1FF), GRIGIO = TextColor.color(0xA9B2C4);

    private Testo() {}

    /** "Prova Font" diventa "ᴘʀᴏᴠᴀ ꜰᴏɴᴛ". */
    public static String sc(String s) {
        StringBuilder out = new StringBuilder(s.length());
        for (char c : s.toLowerCase(Locale.ITALIAN).toCharArray()) {
            int i = NORMALI.indexOf(c);
            out.append(i < 0 ? c : PICCOLE.charAt(i));
        }
        return out.toString();
    }

    /** Componente in maiuscoletto, senza il corsivo automatico degli oggetti. */
    public static Component t(String s, TextColor colore) {
        return Component.text(sc(s), colore).decoration(TextDecoration.ITALIC, false);
    }

    /** Testo normale (nomi di persona, targhe). */
    public static Component n(String s, TextColor colore) {
        return Component.text(s, colore).decoration(TextDecoration.ITALIC, false);
    }

    public static Component prefisso() {
        return Component.text(sc("scirocca") + " » ", ORO);
    }

    /** Messaggio di chat col prefisso del server. */
    public static Component msg(String s, TextColor colore) {
        return prefisso().append(Component.text(sc(s), colore));
    }

    public static Component bianco(String s) {
        return t(s, NamedTextColor.WHITE);
    }

    public static String euro(double v) {
        return String.format(Locale.ITALIAN, "%,.2f €", v);
    }
}
