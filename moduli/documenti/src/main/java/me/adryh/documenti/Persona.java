package me.adryh.documenti;

/** Anagrafica di un giocatore. Le scadenze sono millisecondi veri. */
final class Persona {
    String nome, cognome, sesso;
    int anni, altezza;
    long identita, passaporto, visto;

    String completo() {
        return nome + " " + cognome;
    }

    long scadenza(Documento d) {
        return switch (d) {
            case IDENTITA -> identita;
            case PASSAPORTO -> passaporto;
            case VISTO -> visto;
        };
    }

    void scadenza(Documento d, long quando) {
        switch (d) {
            case IDENTITA -> identita = quando;
            case PASSAPORTO -> passaporto = quando;
            case VISTO -> visto = quando;
        }
    }
}
