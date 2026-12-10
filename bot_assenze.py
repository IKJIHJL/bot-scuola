
import os
import time
import json
import requests
import hashlib

# ====== CONFIGURAZIONE ======
API_URL = "https://www.istitutobandini.it/dada/php/queriesGateway.php"
TUA_CLASSE = "1^ A GRA"
INTERVALLO_SECONDI = 300 

WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK")
STATE_FILE = "stato_assenze.json"
# ============================

def ottieni_eventi():
    payload = {
        "opType": "queryVisibleEventsAndActivities",
        "date1": time.strftime("%Y-%m-%d") 
    }
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "Mozilla/5.0 (bot personale scolastico)"
    }

    try:
        r = requests.post(API_URL, data=payload, headers=headers, timeout=20)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"Errore durante il recupero dei dati: {e}")
        return None

def cerca_assenza(dati_json):
    if not dati_json or "data" not in dati_json:
        return None

    eventi_oggi = dati_json["data"].get("events_date1", [])
    eventi_domani = dati_json["data"].get("events_date2", [])
    tutti_eventi = eventi_oggi + eventi_domani

    eventi_trovati = []
    
    for evento in tutti_eventi:
        testo_evento = json.dumps(evento)
        
        if "1^ A GRA" in testo_evento or "1^A GRA" in testo_evento or "1 A GRA" in testo_evento:
            ora = evento.get("e_ora", "?")
            materia = evento.get("d_materia", evento.get("materia", "Materia N.D."))
            prof = evento.get("d_docente", evento.get("e_nota_pubb", "Prof. N.D."))
            
            sostituto = ""
            if evento.get("d_docente2") or evento.get("e_nota_pubb2"):
                sost = evento.get("d_docente2") or evento.get("e_nota_pubb2")
                sostituto = f" (Sostituto: {sost})"

            messaggio = f"🕒 {ora}ª ora - {materia} - {prof}{sostituto}"
            eventi_trovati.append(messaggio)
            
    return eventi_trovati

def invia_discord(messaggi):
    if not messaggi or not WEBHOOK_URL:
        return

    testo = f"⚠️ **Eventi per la classe {TUA_CLASSE}:**\n" + "\n".join(messaggi)
    if len(testo) > 1900:
        testo = testo[:1900] + "…"

    try:
        r = requests.post(WEBHOOK_URL, json={"content": testo}, timeout=20)
        r.raise_for_status()
        print("Notifica inviata su Discord!")
    except Exception as e:
        print(f"Errore invio Discord: {e}")

def carica_hash_precedente():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f).get("hash")
    except FileNotFoundError:
        return None

def salva_hash(h):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({"hash": h}, f)

def main():
    print(f"Bot avviato per la classe: {TUA_CLASSE}")
    print(f"Controllo ogni {INTERVALLO_SECONDI} secondi...")

    while True:
        dati = ottieni_eventi()
        if dati:
            eventi = cerca_assenza(dati)
            stringa_eventi = str(eventi)
            nuovo_hash = hashlib.sha256(stringa_eventi.encode('utf-8')).hexdigest()
            vecchio_hash = carica_hash_precedente()

            if vecchio_hash is None:
                salva_hash(nuovo_hash)
                print("Prima lettura completata. In attesa di cambiamenti...")
                if eventi:
                    print("Eventi attuali trovati:\n" + "\n".join(eventi))
                else:
                    print("Nessun evento trovato per ora.")
            elif nuovo_hash != vecchio_hash:
                if eventi:
                    invia_discord(eventi)
                else:
                    print("Gli eventi sono stati rimossi.")
                salva_hash(nuovo_hash)
            else:
                print("Nessun cambiamento.")
        
        time.sleep(INTERVALLO_SECONDI)

if __name__ == "__main__":
    main()
