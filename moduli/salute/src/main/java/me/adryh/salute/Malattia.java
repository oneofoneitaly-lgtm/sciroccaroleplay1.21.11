package me.adryh.salute;

/** Le malattie del server, ognuna con la sua cura. */
enum Malattia {
    RAFFREDDORE("il raffreddore", "starnutisci e ti cola il naso.", Farmaco.FAZZOLETTI, true, 20),
    INFLUENZA("l'influenza", "ti senti debole e vai piano.", Farmaco.TACHIPIRINA, true, 0),
    MAL_DI_TESTA("il mal di testa", "ti gira un po' tutto.", Farmaco.ASPIRINA, false, 15),
    MAL_DI_GOLA("il mal di gola", "continui a tossire.", Farmaco.SCIROPPO, true, 20),
    INTOSSICAZIONE("un'intossicazione", "hai lo stomaco sottosopra e tanta fame.", Farmaco.FERMENTI, false, 0),
    EMORRAGIA("una ferita che sanguina", "perdi sangue: fasciala subito.", Farmaco.BENDA, false, 0),
    INFEZIONE("un'infezione", "la ferita si e' infettata.", Farmaco.ANTIBIOTICO, false, 0),
    FRATTURA("una gamba rotta", "zoppichi e non riesci a saltare.", Farmaco.GESSO, false, 0);

    final String nome, sintomo;
    final Farmaco cura;
    final boolean contagiosa;
    /** minuti dopo cui passa da sola, 0 = serve la cura. */
    final int passa;

    Malattia(String nome, String sintomo, Farmaco cura, boolean contagiosa, int passa) {
        this.nome = nome;
        this.sintomo = sintomo;
        this.cura = cura;
        this.contagiosa = contagiosa;
        this.passa = passa;
    }

    String id() {
        return name().toLowerCase();
    }

    static Malattia di(String id) {
        for (Malattia m : values()) {
            if (m.id().equalsIgnoreCase(id)) return m;
        }
        return null;
    }
}
