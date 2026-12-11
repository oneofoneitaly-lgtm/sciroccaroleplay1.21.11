package me.adryh.salute;

/** Gli attrezzi del medico: ognuno trova solo certe cose, per la diagnosi si sceglie quello giusto. */
enum Esame {
    STETOSCOPIO("stetoscopio", "stetoscopio", "ti ascolta il petto", "cuore e polmoni regolari"),
    SFIGMOMANOMETRO("sfigmomanometro", "sfigmomanometro", "ti misura la pressione", "pressione 120/80"),
    OTOSCOPIO("otoscopio", "otoscopio", "ti guarda gola e orecchie", "gola e orecchie pulite"),
    MARTELLETTO("martelletto_riflessi", "martelletto dei riflessi", "ti controlla i riflessi", "riflessi normali"),
    SIRINGA("siringa", "siringa per il prelievo", "ti fa un prelievo di sangue", "analisi del sangue nella norma"),
    RADIOGRAFIA("radiografia", "lastra", "ti fa una radiografia", "nessun osso rotto"),
    DEFIBRILLATORE("defibrillatore", "defibrillatore", "usa il defibrillatore", ""),
    TERMOMETRO("farmaco_termometro", "termometro", "ti misura la febbre", "temperatura 36.5");

    final String modello, nome, azione, normale;

    Esame(String modello, String nome, String azione, String normale) {
        this.modello = modello;
        this.nome = nome;
        this.azione = azione;
        this.normale = normale;
    }

    String tipo() {
        return "med_" + name().toLowerCase();
    }

    static Esame di(String tipo) {
        if (tipo == null) return null;
        for (Esame e : values()) {
            if (e != TERMOMETRO && e.tipo().equals(tipo)) return e;
        }
        return null;
    }

    /** Quello che si vede con questo attrezzo, null se per lui e' tutto normale. */
    String referto(Malattia m) {
        return switch (this) {
            case STETOSCOPIO -> m == Malattia.RAFFREDDORE ? "respiro chiuso e rumoroso"
                    : m == Malattia.INFLUENZA ? "respiro affannoso" : null;
            case SFIGMOMANOMETRO -> m == Malattia.EMORRAGIA ? "pressione bassissima, sta perdendo sangue"
                    : m == Malattia.MAL_DI_TESTA ? "pressione alta" : null;
            case OTOSCOPIO -> m == Malattia.MAL_DI_GOLA ? "gola molto arrossata"
                    : m == Malattia.RAFFREDDORE ? "naso e gola irritati" : null;
            case MARTELLETTO -> m == Malattia.MAL_DI_TESTA ? "riflessi lenti e fastidio alla luce" : null;
            case SIRINGA -> m == Malattia.INFEZIONE ? "globuli bianchi altissimi"
                    : m == Malattia.INTOSSICAZIONE ? "tossine nel sangue" : null;
            case RADIOGRAFIA -> m == Malattia.FRATTURA ? "osso della gamba rotto" : null;
            case TERMOMETRO -> m == Malattia.INFLUENZA ? "febbre a 39.2" : m == Malattia.INFEZIONE ? "febbre a 38.6" : null;
            case DEFIBRILLATORE -> null;
        };
    }
}
