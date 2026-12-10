package me.adryh.base;

import org.bukkit.Location;

/** Chi sa il nome del posto in cui ci si trova (plugin SciroccaRegioni). */
public interface Zone {
    /** Nome della region in quel punto, null se non ce n'e' nessuna. */
    String nome(Location dove);
}
