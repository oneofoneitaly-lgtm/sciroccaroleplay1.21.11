package me.adryh.documenti;

enum Documento {
    IDENTITA("carta_identita", "carta d'identita'"),
    PASSAPORTO("passaporto", "passaporto"),
    VISTO("visto", "visto");

    final String modello, nome;

    Documento(String modello, String nome) {
        this.modello = modello;
        this.nome = nome;
    }

    static boolean uno(String tipo) {
        for (Documento d : values()) if (d.modello.equals(tipo)) return true;
        return false;
    }
}
