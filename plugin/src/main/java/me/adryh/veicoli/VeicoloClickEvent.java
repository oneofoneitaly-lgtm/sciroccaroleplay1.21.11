package me.adryh.veicoli;

import org.bukkit.entity.Player;
import org.bukkit.event.Cancellable;
import org.bukkit.event.HandlerList;
import org.bukkit.event.player.PlayerEvent;
import org.jetbrains.annotations.NotNull;

/** Click destro su un veicolo, prima di salire: chi lo annulla (meccanico, benzina, garage) fa altro. */
public final class VeicoloClickEvent extends PlayerEvent implements Cancellable {
    private static final HandlerList HANDLERS = new HandlerList();
    private final Veicolo veicolo;
    private boolean annullato, soloPasseggero;

    VeicoloClickEvent(Player p, Veicolo veicolo) {
        super(p);
        this.veicolo = veicolo;
    }

    public Veicolo veicolo() {
        return veicolo;
    }

    /** Chi lo chiama (ammanettato) puo' salire ma non guidare. */
    public void soloPasseggero() {
        soloPasseggero = true;
    }

    public boolean isSoloPasseggero() {
        return soloPasseggero;
    }

    @Override
    public boolean isCancelled() {
        return annullato;
    }

    @Override
    public void setCancelled(boolean cancel) {
        annullato = cancel;
    }

    @Override
    public @NotNull HandlerList getHandlers() {
        return HANDLERS;
    }

    public static HandlerList getHandlerList() {
        return HANDLERS;
    }
}
