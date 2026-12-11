package me.adryh.veicoli;

import org.bukkit.entity.Player;
import org.bukkit.event.Event;
import org.bukkit.event.HandlerList;

/** Click su un'auto in mostra. */
public final class EsposizioneClickEvent extends Event {
    private static final HandlerList HANDLERS = new HandlerList();
    private final Player player;
    private final Veicolo veicolo;

    EsposizioneClickEvent(Player player, Veicolo veicolo) {
        this.player = player;
        this.veicolo = veicolo;
    }

    public Player getPlayer() { return player; }
    public Veicolo veicolo() { return veicolo; }

    @Override
    public HandlerList getHandlers() { return HANDLERS; }

    public static HandlerList getHandlerList() { return HANDLERS; }
}
