package me.adryh.base;

import java.util.UUID;

/** Chi tiene i documenti (plugin SciroccaDocumenti) si registra come servizio con questa interfaccia. */
public interface Anagrafe {
    /** {"Nome Cognome", "M" o "F"}, null se non si e' ancora registrato. Chiamata anche dal thread della chat. */
    String[] dati(UUID chi);
}
