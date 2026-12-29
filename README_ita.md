<!-- =============================================================================
HYDRA-UMC-VISION-NODE - Integration parent of the Vision AI Node family
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-VISION-NODE banner" width="100%">
</p>

# 👁️ HYDRA-UMC-VISION-NODE

<p align="center"><a href="README.md">🇺🇸 English</a> | <a href="README_spa.md">🇪🇸 Español</a> | <a href="README_fra.md">🇫🇷 Français</a> | 🇮🇹 <b>Italiano</b> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### 🧠 Nodo IA Edge per Percezione ad Alta Velocità (Hailo-8 + Raspberry Pi CM5)

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Hardware-CM5%20%2B%20Hailo--8-orange.svg" alt="Hardware">
  <img src="https://img.shields.io/badge/Performance-26%20TOPS-green.svg" alt="Performance">
  <img src="https://img.shields.io/badge/Stage-Functional%20v0-yellow.svg" alt="Stage">
  <img src="https://img.shields.io/badge/Tests-679%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.2.7-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-functional-0F6CBD.svg" alt="Maturity">
</p>

---

> **Stato di sicurezza (safety e security):** questo ecosistema non è un sistema di sicurezza certificato. Non esiste ancora un percorso E-STOP hardware, né limiti o interblocchi imposti dal firmware; i comandi di movimento hanno mosso macchine reali solo su una stampante 3D e una macchina pick and place (non su una CNC né su un laser), e nessun arresto qui è una funzione di sicurezza; le immagini firmware sono controllate con CRC-32 e una firma Ed25519, e una compilazione di rilascio rifiuta le chiavi di sviluppo pubblicate (i bootloader di URTC dietro il relè non usano più una chiave condivisa: la scheda principale verifica un record Ed25519 rispetto a una tabella di chiavi pubbliche, e una scheda di espansione installa un'immagine solo se la scheda principale le ha confermato proprio quell'immagine); TLS e TLS reciproco sono opzionali e disattivati per impostazione predefinita; nessuna scheda propria è stata ancora assemblata o provata. Leggi la [base di sicurezza](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md) e il [modello delle minacce](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md) prima di fidarti di qualsiasi affermazione qui per la sicurezza di una persona.

---

## 📋 In breve

| | |
|---|---|
| Versione | `0.2.7` |
| Maturità | Funzionale |
| Test | 679 (`python -m pytest -q tests`) |
| Tecnologia | Python / CM5 / Hailo-8 |
| Destinazione | Il Raspberry Pi CM5 di una cella HYDRA-UMC |
| Su hardware reale | Solo simulato: provato con emulatori, test double o simulatori; per questa versione non risulta alcuna esecuzione su hardware reale |

**Vai a:** [Panoramica](#-panoramica) · [Architettura](#-architettura) · [Avvio rapido](#-avvio-rapido) · [Test](#-test) · [Struttura del repository](#-struttura-del-repository) · [Progetti correlati](#-progetti-correlati)

## 🚦 Stato del progetto

Ogni riga è una parte di questo repository e il semaforo dice a che punto è oggi. È scritta in base a ciò che il repository può mostrare (test, compilazioni, esecuzioni), non a ciò che è previsto.

🟢 Fatto e verificato · 🟡 Funziona, con limiti noti · 🟠 Fatto a metà o non ancora verificato · 🔴 Non fatto o non funzionante

| Area | Stato | Cosa significa qui |
|---|---|---|
| Software | 🟡 | Funziona per il suo scopo principale; la verifica di onestà di questo README elenca ciò che manca ancora |
| Test | 🟢 | 679 test automatici, eseguiti a ogni modifica |
| Hardware reale | 🟠 | Solo simulato: provato con emulatori, test double o simulatori; per questa versione non risulta alcuna esecuzione su hardware reale |
| Interfaccia e protocolli | 🟡 | Le rotte o i messaggi offerti sono documentati e provati con un client; non tutti i client li hanno ancora usati |
| Integrazione | 🟠 | I suoi messaggi e le sue rotte sono verificati rispetto ai contratti condivisi dell'SDK; non ha ancora funzionato insieme all'apparecchiatura reale |
| Sicurezza | 🟡 | Il controllo degli accessi, i limiti d'ingresso o le firme sono implementati e provati su un computer; nessuno al di fuori del progetto li ha rivisti |
| Distribuzione | 🟡 | Installato come servizio sul banco prova CM5 con il suo installatore e la sua unità; riavviato a ogni aggiornamento |
| Esercizio | 🟡 | Espone /metrics nel formato testo di Prometheus con un riepilogo dello stato; non è ancora collegato a un pannello di monitoraggio |
| Aggiornamenti | 🟡 | Si aggiorna con HYDRA-UMC-UPDATER (treni firmati, copie di sicurezza e ripristino provati su un computer) |
| Documentazione | 🟢 | README in otto lingue, verificato rispetto al manifesto a ogni modifica |

## 🎯 Panoramica

**HYDRA-UMC-VISION-NODE** è il motore di percezione dedicato dell'ecosistema HYDRA-UMC. Pensato per girare sul Raspberry Pi Compute Module 5 abbinato a un acceleratore IA Hailo-8 M.2, il suo compito previsto è gestire flussi video massicci fino a 8 telecamere USB 3.0 simultanee.

È pensato per fare da «riflessi» del sistema: tracciamento di oggetti, ispezione dei difetti e monitoraggio di sicurezza senza sovraccaricare l'orchestratore centrale (previsto: nulla di tutto ciò gira ancora su un Hailo-8 e non si dichiara alcuna precisione).

Questo progetto è il **genitore di integrazione** della famiglia Vision AI Node: non fa tutto questo lavoro da solo, è il nodo a cui si collegano i 4 figli specializzati sotto, ciascuno con una singola responsabilità:

* 🔑 **Token Bearer opzionale:** su loopback l'API non richiede token; fuori dal loopback rifiuta di avviarsi senza (`--token-file` o `HYDRA_UMC_VISION_NODE_TOKEN`). Con un token impostato, ogni richiesta deve inviare `Authorization: Bearer <token>` (confronto a tempo costante); solo `GET /stats`, il percorso di salute del manifesto, resta aperto. *(implementato)*
* **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — cattura e pre-elabora i flussi camera consumati da questo nodo.
* **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — compila e versiona i modelli `.hef` che questo nodo carica sulla sua NPU Hailo-8.
* **[HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES)** — è pensato per trasformare la percezione di questo nodo in rilevamento di intrusioni e richieste di E-STOP (solo logica v0; nessun rilevatore la alimenta ancora).
* **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — è pensato per trasformare la percezione di questo nodo in correzioni cinematiche di posa (ancora nessuna stima di posa da telecamera).

### Punti Chiave

* 🧩 **Verifica di disponibilità della famiglia (v0):** il vero sottocomando `family-status` legge il proprio `hydra-umc.project.json` di ciascuno dei 4 veri figli e riporta presenza/versione/maturità/ruolo - onesto per un genitore di integrazione che non esegue ancora alcun runtime Hailo-8 o pipeline camera in proprio.
* 🩺 **Manifesto della pipeline, validazione dei frame e modalità degradata (v0):** un manifesto reale e ispezionabile della forma della pipeline di percezione di questo nodo (quali fasi richiedono una camera, un acceleratore, o nessuno dei due), una validazione reale e strutturale della corruzione di un buffer di frame grezzo, e un rilevamento reale della modalità degradata che sonda onestamente hardware camera/Hailo-8 reale e riporta esattamente quali fasi possono girare ora - tramite i nuovi sottocomandi `pipeline-status` e `validate-frame`.
* 🌐 **API JSON/HTTP (v0):** il sottocomando reale `serve` espone `family-status`/`pipeline-status`/`validate-frame` come API HTTP (`GET /family-status`, `GET /pipeline-status`, `POST /validate-frame`, più `GET /stats`) - esattamente le stesse funzioni eseguite dai sottocomandi CLI, sopra `http.server`, senza alcuna dipendenza extra. Vedi "L'API JSON/HTTP" più sotto e [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md).
* 🏷️ **Lettura del codice della scheda:** `POST /read-code?width=W&height=H&channels=N` riceve un fotogramma grezzo come corpo (la stessa forma di `/validate-frame`) e restituisce i codici DataMatrix che contiene, per il bridge pick-and-place che confronta il codice di una scheda con la scheda del suo lavoro. Il decodificatore è `pylibdmtx`, una dipendenza opzionale importata al primo uso: senza di essa la rotta risponde `503` e dice cosa installare, e le altre rotte non ne risentono. Il testo di un codice è limitato (ASCII stampabile, al massimo 256 caratteri, al massimo 16 codici). Testato con un decodificatore simulato; non provato su un'etichetta reale. *(implementato)*
* 🚀 **Accelerazione hardware (previsto):** l'obiettivo è l'esecuzione nativa di modelli HEF su Hailo-8 (26 TOPS) - la toolchain che compila questi modelli è un progetto separato ([HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)), non qualcosa che questo nodo costruisce da sé.
* 📷 **Elaborazione multi-flusso (previsto):** analisi simultanea fino a 8 flussi camera ad alta risoluzione, catturati a monte da [HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER).
* 🎯 **Percezione di precisione (previsto):** progettato attorno ad architetture della famiglia YOLO per il rilevamento di componenti industriali.
* 🛡️ **Sicurezza attiva (previsto):** mappatura dell'occupazione in tempo reale che alimenta [HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES) per il rilevamento di intrusioni umane.
* 🧩 **Perché esiste:** senza un nodo dedicato, il lavoro di percezione sovraccaricherebbe il core real-time STM32H757 dentro [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC) (che non ha cicli liberi per questo), oppure costringerebbe ogni fotogramma a viaggiare verso una GPU remota, aggiungendo una latenza che il loop di sicurezza non può permettersi. Eseguirlo su CM5 + Hailo-8, fisicamente accanto al robot, mantiene il ciclo rileva → correggi → (se serve) E-STOP locale e veloce.
* 🖼️ **Formato di pixel e passo di riga nelle specifiche dei fotogrammi:** una specifica può nominare un formato di pixel (`GRAY`, `RGB`, `BGR`, `RGBA`, `BGRA`, `YUYV`, `NV12`) e un passo di riga; la dimensione attesa li segue e una combinazione impossibile è segnalata come `invalid_spec`. Un controllo del fotogramma congelato segnala un sensore che restituisce byte per byte lo stesso fotogramma (`frozen_frame`).
* 🩺 **`family-status --live` (disattivato per impostazione predefinita):** oltre a leggere i manifesti, interroga una volta ogni figlio che dichiara un servizio, con un timeout breve e su loopback salvo diversa indicazione di `--host`, e stampa la latenza e la versione che ciascuno riporta; fallisce quando uno non risponde.
* 🎞️ **`serve --vision-sim FILE` (disattivato per impostazione predefinita, solo simulazione):** sorgenti di fotogrammi simulate (un generatore sintetico deterministico e una cartella di fotogrammi raw o PGM/PPM), un registro di modelli con formato, dimensione di ingresso, precisione e dispositivo (`cpu` o `hailo`) dichiarati, e una scelta deterministica del modello migliore per i dispositivi che l'host dichiara nel file (non si rileva nulla), con la ragione della scelta e di ogni scarto, più un ciclo con un modello finto che alimenta i percentili di latenza. Aggiunge `GET /models`, `GET /sources`, `POST /models/select` e `POST /inference/simulate`; senza l'interruttore rispondono 404. Non c'è inferenza reale né telecamera reale: una sorgente telecamera o RTSP richiede ancora hardware. Un'esecuzione ha un tempo massimo reale (`limits.maxRunSeconds` del file, 10 s per impostazione predefinita; zero o negativo rifiuta il file): oltre, torna il risultato parziale marcato `truncated: true` con il motivo, e gira una sola simulazione alla volta (`409` per una seconda) mentre le altre rotte continuano a rispondere. L'orologio viene letto anche all'interno di un fotogramma, tra blocchi di `limits.chunkBytes` (256 KiB per impostazione predefinita), quindi un'esecuzione supera il limite al massimo di un blocco.
* 🧍 **Posizioni delle persone per le zone di sicurezza (`loopback.cellPeople`, disattivato per impostazione predefinita, solo simulazione):** `GET /cell-people` dice dove sono le persone viste da una telecamera dall'alto, in metri nel riferimento delle zone (contratto `CellPositions`, sempre `"evidence": "simulator"`), oppure perché non può vedere: nessuna immagine o una vecchia, nessuna calibrazione o scaduta, un segno di riferimento che non è al suo posto (telecamera coperta, al buio o spostata), un rilevamento che potrebbe essere una persona, una persona tagliata dal bordo. `python tools/cell_people_sim.py check` prova la catena fino a HYDRA-UMC-SAFETY-ZONES. Non è stata usata alcuna telecamera né rilevatore di persone reale; non è una funzione di sicurezza certificata e non sostituisce alcun arresto fisico.
* 🔁 **Catena di riferimento «loopback» (spenta di default, senza Hailo):** il blocco `loopback` del file di `--vision-sim` attiva `POST /loopback/run`, che prende fotogrammi da una sorgente simulata o dal flusso MJPEG di VISION-STREAMER, esegue un rilevatore banale su CPU (soglia di luminosità, nessuna precisione dichiarata) e risponde per fotogramma con un `FrameMeta` e un `DetectionFrame` del contratto della catena, quest'ultimo con l'identità del rilevatore. Provato con uno streamer e un decodificatore finti; nessuna telecamera reale.
* 🧭 **Il modello viene dal registro (spento di default):** il blocco `registry` dello stesso file indica il servizio DETECTION-HEF, il modello e l'architettura di destinazione (`HAILO8` e `hailo8` sono lo stesso chip). All'avvio e con `POST /models/resolve` il nodo interroga `GET /registry/load` e `GET /pipeline-status` raggiunge `full` solo quando il registro dice che il modello è pronto; un modello assente, un checksum errato, un altro chip o un registro che non risponde lo lasciano in `degraded_model_not_ready`.
* 🩺 **Un `GET /health` uniforme, chiuso per impostazione predefinita:** `serve --health-open` (o `HYDRA_UMC_VISION_NODE_HEALTH_OPEN=1`) fa rispondere il servizio a `GET /health` con `{"status": "ok", "service": ..., "version": ...}`, lo stesso corpo in ogni servizio della famiglia; senza l'interruttore la route risponde `404` come una route inesistente. Chi non è in loopback deve presentare il token bearer del servizio, e il corpo non contiene percorsi, configurazione né segreti.
* 🪪 **L'identità di HYDRA-UMC-SERVER, disattivata per impostazione predefinita:** `serve --identity-key-file FILE` (o `HYDRA_UMC_VISION_NODE_IDENTITY_KEY_FILE=FILE`) fa accettare al servizio il token firmato che il server emette al login, oltre al proprio token: un visualizzatore può leggere ma non modificare, e una richiesta senza credenziali viene rifiutata anche in loopback. Senza l'interruttore non cambia nulla.

**Verifica di onestà - cosa funziona davvero oggi:** l'invocazione senza argomenti stampa ancora identità/versione/ruolo, ma ora esistono tre sottocomandi reali: `family-status [--workspace PERCORSO]` (legge i manifesti reali propri dei 4 figli reali), `pipeline-status` (sonda hardware reale e riporta il modo reale e onesto - `full`, oppure un modo degradato onesto su una macchina senza camera/Hailo-8, come questa macchina di sviluppo) e `validate-frame <percorso> --width --height` (verifica reale di corruzione strutturale di un buffer di frame). Nulla del runtime Hailo-8, dell'API di controllo gRPC o della supervisione reale dei figli esiste ancora - sono la ragione d'essere di questo progetto, non qualcosa che fa oggi. Vedi [`CHANGELOG.md`](CHANGELOG.md) per ciò che è stato consegnato esattamente finora, e la sezione "Stato Attuale e Prossimi Passi" più sotto per ciò che resta aperto.

**Limiti dell'API:** `POST /validate-frame` rifiuta frame superiori a 8192x8192x4 o 64 MiB (e dimensioni non positive) prima di leggere il corpo, e `?workspace=` può puntare solo all'interno del workspace con cui il server è stato avviato. In un container il workspace proviene da `HYDRA_UMC_WORKSPACE` (monta i repository fratelli in sola lettura su `/workspace`, come fa `docker-compose.yml`). L'unità systemd mantiene il vero `/dev` perché funzionino le sonde di telecamera e acceleratore, e limita i dispositivi con `DevicePolicy=closed` invece di `PrivateDevices`.

## 🧩 Ruolo in HYDRA-UMC

**HYDRA-UMC-VISION-NODE** è il genitore di integrazione della famiglia Vision AI Node. Non esegue la telecamera, l'acceleratore o il rilevamento: verifica che i suoi quattro figli siano presenti e pronti, descrive la catena di percezione fase per fase, convalida fotogrammi grezzi della telecamera e legge codici DataMatrix.

> **Piattaforma:** dove questo README dice CM5, intende il banco pilota che funziona oggi; la piattaforma di destinazione di HYDRA-UMC è un NVIDIA Jetson Orin NX da 16 GB, un progetto non costruito né provato.

## 🏛️ Architettura

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-VISION-NODE architecture" width="100%">
</p>

<details>
<summary>Versione testuale del diagramma (Mermaid)</summary>

```mermaid
flowchart TB
    CAM["8x Telecamere USB 3.0"] --> STREAMER["HYDRA-VISION-STREAMER<br/>(Pipeline GStreamer)"]
    STREAMER --> NPU["NPU Hailo-8<br/>(Esecuzione Modelli HEF)"]
    NPU --> DETECT["Rilevamento e Segmentazione"]
    DETECT --> API["VISUAL-SERVOING-API"]
    API --> CORE["HYDRA-UMC Core (STM32H757)"]
    DETECT --> SAFETY["SAFETY-ZONES (E-STOP)"]
```

</details>

### FLUSSO DI SISTEMA PREVISTO

Il diagramma sotto è il flusso dati obiettivo verso cui viene costruito questo scheletro - documenta la decisione architetturale, non una pipeline funzionante oggi.

### INFORMAZIONI TECNICHE AVANZATE

### Perché questo progetto è il genitore di integrazione (e cosa significa in pratica)

Dei 5 progetti della famiglia Vision AI Node, questo è l'unico che:

* Contiene una cartella **`os/`** — la configurazione dell'immagine di sistema HydraOS condivisa per l'host CM5. I 4 figli girano come processi/container *sopra* quest'unica immagine di sistema condivisa; nessun motivo per cui ognuno abbia una propria copia.
* Contiene una cartella **`models/`** — i modelli `.hef` compilati realmente caricati sulla NPU Hailo-8 a runtime. [HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF) è dove questi modelli vengono *compilati e versionati*; questo nodo è dove vive la *copia servita in esecuzione*, perché è il processo proprietario dell'handle del dispositivo Hailo-8.
* Contiene **`docker-compose.yml`** — vedi sotto.

Nessuno dei 5 progetti contiene cartelle `hardware/` o `firmware/`: CM5 + Hailo-8 è hardware già esistente senza una scheda propria da progettare, a differenza (ad esempio) delle schede STM32H757/STM32G474 su misura dentro [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC).

### `docker-compose.yml`: la mappa di integrazione, costruita dai Dockerfile dei figli (costruita e avviata in CI)

`docker-compose.yml` nella radice del progetto definisce il servizio di questo nodo più i 4 figli, collegati con i devices/volumes/ports che ci si aspetta servano a ciascuno (il device Hailo-8, i device V4L2 per telecamera, le porte gRPC verso il core HYDRA-UMC). È ampiamente commentato per spiegare *perché* c'è ogni pezzo. Tutti e 4 i figli hanno ora un proprio `Dockerfile` e lo stack è costruito da essi, e un job di CI clona i 4 figli, costruisce le 5 immagini e avvia il nodo, poi interroga `/stats` (richiede `HYDRA_UMC_VISION_NODE_TOKEN`, perché il nodo ascolta su tutti gli indirizzi nel contenitore). **Non è mai stato eseguito su un CM5 con il vero Hailo-8 e telecamere reali**: le associazioni dei dispositivi sono state verificate a mano contro le vere unità systemd del CM5. Esiste affinché la forma dell'integrazione sia decisa e documentata una sola volta invece che improvvisata separatamente da ogni figlio.

### Decisioni di design già prese in questo scheletro

* **La versione viene letta dai metadati del pacchetto installato, non è hardcoded.** `main.py` chiama `importlib.metadata.version("hydra-umc-vision-node")` invece di mantenere una seconda stringa `__version__` da qualche parte nel pacchetto. Questo significa che `bump_version.py` ha un solo posto da modificare (`pyproject.toml`), e la versione stampata non può mai disallinearsi silenziosamente.
* **L'incremento "contachilometri" tocca automaticamente solo `PATCH`/`MINOR`.** `bump_version.py` incrementa `PATCH` a ogni bump, con riporto a `MINOR` oltre il 9, e da `MINOR` a `MAJOR` oltre il 9 - ma non incrementa mai `MAJOR` da solo. `MAJOR` è una decisione umana e semantica deliberata (un vero traguardo architetturale), non qualcosa che uno script di build dovrebbe decidere da solo. È la stessa convenzione già usata nel resto dell'ecosistema (vedi `HYDRA-UMC-EDITOR-URDF/bump_version.py` e `HYDRA-UMC-SUITE/bump_version.py`).
* **gRPC/Protobuf, non REST, per l'API di controllo prevista** (vedi badge sopra) - scelto perché il loop percezione → correzione → firmware in cui vive questo nodo è sensibile alla latenza e parla con altri servizi Python/embedded sulla stessa LAN, dove il framing binario e il supporto streaming di gRPC si adattano meglio di JSON su HTTP. Non ancora implementato; documentato qui perché la direzione sia chiara prima che arrivi il codice.
* **`family-status` legge il manifesto proprio di ciascun figlio invece di una lista mantenuta a mano.** `hydra-umc.project.json` è già l'unica fonte di verità di cui si fidano la dashboard/l'updater dell'ecosistema - una seconda lista qui andrebbe alla deriva nel momento in cui la maturità reale di un figlio cambiasse e nessuno si ricordasse di aggiornarla.
* **Un checkout fratello mancante è un "not found" reale e onesto, non un crash.** Un parent di integrazione non può davvero sapere se uno sviluppatore ha tutti e 4 i figli effettivamente checkoutati in locale - `manifest.py` restituisce `None` per ogni modalità di errore reale (repo mancante, file mancante, JSON malformato) così che `family-status` possa segnalarlo chiaramente invece di sollevare un'eccezione.
* **Perché il rilevamento della modalità degradata è diviso in una sonda e una funzione di decisione pura.** `camera_available()`/`accelerator_available()` di `hardware.py` sono le uniche parti che toccano mai hardware reale (un device node Linux); `determine_mode()`/`active_stages()` accettano semplici booleani e contengono la vera logica decisionale. Questa separazione è ciò che permette di testare ogni combinazione hardware reale (completa, senza fotocamera, senza acceleratore, senza alcun hardware) direttamente e in modo deterministico, senza simulare un filesystem né avere bisogno di hardware CM5+Hailo-8 reale per dimostrare che la logica è corretta.
* **Perché la validazione del frame controlla solo la struttura, non il contenuto dei pixel.** Rilevare un buffer troncato/sovradimensionato o uno sospettosamente uniforme (un sensore bloccato, una cattura vuota) è una validazione reale, utile e indipendente dall'hardware che non richiede alcuna immagine di riferimento né alcuna fotocamera per essere testata onestamente. Decidere se il CONTENUTO reale di un frame sembra sbagliato (sfocatura, esposizione, una vera metrica di qualità visiva) è un problema fondamentalmente diverso e molto più difficile che richiederebbe frame reali catturati per calibrarsi - esplicitamente fuori dall'ambito di questa v0.

## 🖼️ Schermate

Catturate su un banco di prova con dati di esempio inventati e senza alcuna installazione reale dietro.

<p align="center">
  <img src="images/screenshots/family.png" alt="Stato della famiglia" width="100%">
</p>

<p align="center"><em>`family-status` legge i quattro servizi del nodo e ne riporta versione e maturità.</em></p>

## 🚀 Avvio rapido

Richiede Python 3.10 o successivo.

```bash
./build.sh  # Linux, macOS (build.bat on Windows)
./run.sh family-status
./run.sh pipeline-status
./run.sh validate-frame frame.raw --width 640 --height 480
./run.sh serve --port 8105
```

## 🧪 Test

679 test automatici si eseguono con `python -m pytest -q tests`. Non richiedono hardware né nulla al di fuori di questa macchina.

La CI esegue `HYDRA_UMC_CI=1 python tools/ci_validate.py`, che controlla il manifesto, i documenti, gli otto README e le immagini.

## 🏗️ Compilazione e rilascio

### Prerequisiti

* **Python 3.10 o superiore** nel `PATH` (verificato via `python3`/`python` - gli script provano entrambi).
* Non serve ancora alcun SDK Hailo di sistema, GStreamer o altra dipendenza nativa - lo scheletro ha **zero dipendenze di terze parti a runtime** (`dependencies = []` in `pyproject.toml`). Verranno aggiunte man mano che arriverà la logica reale corrispondente.
* Spazio su disco sufficiente per un ambiente virtuale locale (creato sotto `.venv/`, poche decine di MB in questa fase).

### Passo dopo passo - cosa fa davvero ogni comando

```bash
# Linux / macOS
./build.sh
```

1. **Lettura della versione** - legge e stampa la versione del progetto; compilare non la cambia mai (solo `python tools/hydra_project_tool.py bump` la alza).
2. **Ambiente virtuale** — crea `.venv/` se non esiste già (sicuro da rieseguire; un `.venv/` esistente viene riutilizzato, non ricreato).
3. **Installazione editabile** — `pip install -e .` installa questo pacchetto in `.venv` in modalità "editabile", quindi le modifiche al codice sotto `src/` hanno effetto immediato senza reinstallare, e registra l'entry point da console `hydra-umc-vision-node` usato da `run.sh`.
4. **Compile-check** — `python -m compileall -q src` compila in bytecode ogni file `.py` sotto `src/`, individuando errori di sintassi in tutto il pacchetto anche in file mai realmente importati da `main.py`.
5. **Suite di test reale** — `pytest tests/` esegue tutti i 679 test.

Lo script usa `set -euo pipefail` e si ferma al primo passo che fallisce, stampando `Build complete.` (`build.sh`) / `== Build OK ==` (`build.bat`) solo se tutti e 5 i passi hanno avuto successo.

```bash
./run.sh
```

Individua l'interprete Python dentro `.venv` (gestisce sia il layout POSIX `.venv/bin/python` sia quello Windows `.venv/Scripts/python.exe`, poiché questo repo è sviluppato in modo cross-platform) ed esegue `python -m hydra_umc_vision_node.main`, inoltrando eventuali argomenti.

L'invocazione nuda stampa nome + versione + ruolo:

```text
HYDRA-UMC-VISION-NODE v0.2.7
High-speed perception edge AI node (Hailo-8 + CM5) - integration parent of Vision-Streamer, Detection-HEF, Safety-Zones and Visual-Servoing-API.
```

Il sottocomando reale `family-status` controlla il checkout locale effettivo:

```bash
./run.sh family-status
./run.sh family-status --workspace /path/to/some/other/checkout

# Windows
run.bat family-status
```

Per default usa la directory padre di questo repo - il vero layout a checkout fratelli già usato da questo ecosistema. Esce con `1` se manca un vero figlio.

Il sottocomando reale `pipeline-status` sonda l'hardware reale e riporta il risultato reale e onesto:

```bash
./run.sh pipeline-status
```
```json
{
  "manifest": { "version": "0.1.0", "stages": [ "..." ] },
  "cameraPresent": false,
  "acceleratorPresent": false,
  "mode": "degraded_no_hardware",
  "runnableStages": ["preprocess", "postprocess", "publish"],
  "skippedStages": ["capture", "inference"]
}
```

Su questa macchina di sviluppo (nessun CM5, nessun Hailo-8, nessuna fotocamera) questa è la risposta reale e onesta - codice di uscita `1` (qualsiasi cosa tranne la modalità `full`). Il sottocomando reale `validate-frame` controlla un file di buffer frame grezzo per corruzione strutturale:

```bash
./run.sh validate-frame path/to/frame.raw --width 1920 --height 1080
# Frame OK: path/to/frame.raw matches 1920x1080x3 (6220800 bytes)

./run.sh validate-frame path/to/truncated.raw --width 1920 --height 1080
# Frame INVALID: path/to/truncated.raw
#   [size_mismatch] frame buffer is ... bytes, expected 6220800 bytes ... - likely truncated or corrupt
```

```bat
:: Windows - stessi passi, sintassi batch
build.bat
run.bat
```

### L'API JSON/HTTP

Il sottocomando reale `serve` esegue `family-status`/`pipeline-status`/`validate-frame` come una API JSON/HTTP invece di una singola chiamata CLI - la stessa convenzione già usata dagli altri `api.py` di questa famiglia, costruita su `http.server` della libreria standard (`ThreadingHTTPServer`), senza alcuna dipendenza di runtime aggiuntiva:

```bash
./run.sh serve --addr 127.0.0.1 --port 8094
```

| Rotta | Metodo | Note |
|---|---|---|
| `/family-status` | `GET` | Uguale al sottocomando `family-status`. Il parametro opzionale `?workspace=PERCORSO` sovrascrive il workspace predefinito del server solo per quella richiesta. |
| `/pipeline-status` | `GET` | Uguale al sottocomando `pipeline-status`. |
| `/read-code` | `POST` | I codici DataMatrix di un fotogramma grezzo inviato come corpo, con `?width=W&height=H` e `channels` facoltativo (3 per impostazione predefinita) come per `/validate-frame`; risponde `{"codes": [...], "count": N}`, oppure `503` se `pylibdmtx` non è installato. |
| `/validate-frame` | `POST` | Stessa verifica del sottocomando `validate-frame`, ma i byte grezzi del frame viaggiano nel corpo della richiesta invece che come percorso file lato server - un chiamante remoto non ha nessun percorso locale sul filesystem di questo server da passargli. Richiede i parametri `?width=W&height=H` (`channels` opzionale, default `3`). |
| `/stats` | `GET` | Riporta il percorso del workspace predefinito del server. |

Esempio di `/validate-frame`, con lo stesso fixture variato di 48 byte del percorso CLI sopra:

```bash
curl -X POST "http://127.0.0.1:8094/validate-frame?width=4&height=4&channels=3" --data-binary @vn_good_frame.raw
# {"valid": true, "expectedBytes": 48, "actualBytes": 48, "issues": []}
```

Ogni rotta risponde con un corpo di errore onesto (`{"error": "..."}`) e il codice HTTP corrispondente - `400` per parametri di query errati o mancanti, `404` per una rotta sconosciuta - invece di fallire in silenzio. Riferimento completo rotta per rotta: [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md).

### Risoluzione dei problemi

* **`python`/`python3` non trovato** — installa Python 3.10+ e assicurati che sia nel `PATH`; `build.sh` usa `python3`, `build.bat` usa `python`.
* **`compileall` fallisce** — significa che è stato introdotto un vero errore di sintassi sotto `src/`; lo script di build esce con codice diverso da zero senza creare/aggiornare l'installazione, di proposito, così un pacchetto rotto non viene mai presentato come "build riuscita".
* **`run.sh`/`run.bat` dice "No `.venv` found"** — `build.sh`/`build.bat` deve essere eseguito almeno una volta prima; `run.sh`/`run.bat` non crea mai l'ambiente da solo, solo i build lo fanno.
* **Installazione editabile obsoleta dopo un pull** — elimina `.venv/` e riesegui `build.sh`/`build.bat`; raramente necessario, poiché `pip install -e .` normalmente recepisce le modifiche al codice senza reinstallare.

## 📂 Struttura del repository

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-VISION-NODE" width="100%">
</p>

<details>
<summary>Versione testuale dell'albero</summary>

```text
HYDRA-UMC-VISION-NODE/
├── src/hydra_umc_vision_node/   codice sorgente
│   ├── __init__.py              Descrizione e versione del pacchetto
│   ├── manifest.py              Vero lettore difensivo del manifesto di un progetto fratello
│   ├── family.py                Vera verifica di prontezza della famiglia sui 4 figli reali
│   ├── live.py                  Salute in tempo reale dei figli (--live)
│   ├── pipeline.py              Vero manifesto della pipeline di percezione (stadi + esigenze hardware)
│   ├── pose.py                  Fonte di posa in simulazione: una camera stenopeica su una superficie piana dà una PoseEstimate per rilevamento
│   ├── frame.py                 Vera validazione di corruzione del frame, indipendente dall'hardware
│   ├── hardware.py              Vere sonde fotocamera/acceleratore + logica di modalità degradata
│   ├── api.py                   Superficie JSON/HTTP semplice (http.server di stdlib) sui 3 sottocomandi reali
│   ├── main.py                  Entry point + sottocomandi reali `family-status`/`pipeline-status`/`validate-frame`
│   ├── access.py                Token Bearer facoltativo per l'API HTTP (non serve su loopback, obbligatorio fuori da esso)
│   ├── codes.py                 Legge i codici DataMatrix in un fotogramma grezzo (l'identità di una scheda in una cella pick-and-place)
│   └── compat_record.py         Con cosa è stato prodotto un insieme di rilevamenti (modello, versione, SHA-256, architettura) e se è ancora valido
├── tests/                       Test reali: lettura manifesto, stato famiglia, pipeline, frame, hardware, api, CLI, posa
├── docs/                        Documentazione e riferimento API
├── images/                      Banner e schermate del README
├── systemd/                     unità di servizio
├── tools/                       strumenti del progetto e controlli della CI
├── .github/                     workflow di CI e modelli di segnalazione
├── pyproject.toml               Metadati pacchetto, dipendenze, versione contachilometri
├── bump_version.py              Incremento di versione stile contachilometri (eseguito solo dal comando `bump` esplicito)
├── bump_manifest_version.py     Sincronizza la versione di hydra-umc.project.json con quella nativa (--sync)
├── build.sh / build.bat         venv + installazione editabile + compile-check
├── run.sh / run.bat             Esegue l'entry point dal venv locale
├── docker-compose.yml           Mappa di integrazione dei 4 figli (costruita in CI)
├── CHANGELOG.md                 Storico versione per versione (schema contachilometri, senza date)
├── Dockerfile                   immagine del container
├── build-test.sh                controllo di build senza modifiche
├── hydra-umc.project.json       manifesto: versione, maturità, famiglia
└── test.sh                      esegue i test
```

</details>

## 🗺️ Roadmap e limiti noti

**Limiti noti oggi**

**Cosa funziona oggi:** una vera verifica di disponibilità della famiglia (`manifest.py`/`family.py`), un vero manifesto della pipeline e un vero rilevamento del modo degradato (`pipeline.py`/`hardware.py`) che sonda onestamente hardware camera/Hailo-8 reale, una vera validazione di corruzione dei frame indipendente dall'hardware (`frame.py`), i sottocomandi CLI `family-status`/`pipeline-status`/`validate-frame` più un sottocomando `serve` che espone i tre come API JSON/HTTP (`api.py`), 679 test reali che passano (vedi [`CHANGELOG.md`](CHANGELOG.md) per l'output esatto di build/run catturato), un incremento di versione contachilometri integrato nel build, e una mappa di integrazione completamente documentata per i 4 figli in `docker-compose.yml` (costruita dai Dockerfile dei figli, costruita e avviata in CI).

**Cosa resta aperto, senza ordine particolare e senza calendario impegnato:**

* L'inizializzazione reale del runtime Hailo-8 e il loop di inferenza.
* L'API di controllo gRPC verso il core HYDRA-UMC.
* Supervisione reale dei 4 servizi figli (oggi `docker-compose.yml` documenta solo la forma prevista).
* Sincronizzazione della pipeline multi-camera una volta che [HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER) avrà una vera pipeline di cattura con cui sincronizzarsi.
* Eseguire `docker-compose.yml` su un CM5 con il vero Hailo-8 e telecamere reali (la CI costruisce già le 5 immagini e avvia il nodo, senza dispositivi).

## 🌍 Lingue

Questo README e i documenti del repository esistono in otto lingue: inglese, spagnolo, tedesco, francese, italiano, giapponese, cinese e portoghese (Portogallo). Sono scritti insieme e la CI verifica che gli otto file abbiano le stesse sezioni e gli stessi link. Questo repository non ha uno schermo né un catalogo di messaggi propri, quindi non ci sono stringhe di interfaccia da tradurre.

## 🔗 Progetti correlati

Questo progetto fa parte dell'ecosistema robotico HYDRA-UMC dello stesso autore (JuanenRac / Electro Hobby 3D). Vale la pena conoscerlo, poiché una richiesta potrebbe in realtà riguardare uno di questi invece di questo repository.

**Progetti Figli** — ciascuno è una fase specifica o un consumatore della pipeline di percezione Hailo-8 di questo nodo
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — registro reale di modelli compilati con verifica di caricamento sicuro per architettura Hailo/checksum.
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — generatore reale di pipeline GStreamer + config MediaMTX, con una vera barriera di integrazione HailoRT.
- **[HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES)** — logica v0 di violazione zona, freschezza di calibrazione e richiesta E-STOP che legge le posizioni degli oggetti da un file; nessun rilevatore la alimenta e nessun E-STOP fisico è ancora collegato.
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — legge di correzione Position-Based Visual Servoing con autorizzazione condizionata allo stato di zona; ancora nessuna stima di posa da telecamera.

**Direttamente Correlati**
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — il progetto della scheda madre del braccio robotico: host NVIDIA Jetson Orin NX + STM32H757 dual-core (la CM5 resta il banco pilota), pensato per coordinare fino a 8 bracci utensile via CAN-OTA/SPI-OTA (firmware in fase iniziale; nessuna scheda assemblata per ora); non esiste ancora un ciclo percezione/E-STOP tra questo nodo e quel firmware.
- **[HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)** — hub di integrazione per la pipeline cognitiva Hailo-10 (orchestrazione LLM/VLA/voce), costruito come strato semantico direttamente sopra l'output di percezione di questo nodo.

**Fa Anche Parte dell'Ecosistema**

*Hardware e Piattaforma di Base*
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — livello prodotto riproducibile su Raspberry Pi OS per il CM5: agente in sola lettura, config/profili validati, provisioning WiFi al primo contatto.
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — il contratto JSON-Schema condiviso e la barriera software di controllo dei job contro cui ogni bridge valida i propri comandi (non è una funzione di sicurezza certificata).
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — registro dichiarativo e validatore di manifesti adattatore per connettori di macchine esterne; estende la propria idea di contratto dell'SDK alle macchine esterne senza sostituire i progetti di gateway industriale.

*Backend Centrale e Client*
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — il vero backend headless (REST/WebSocket) con cui parla davvero ogni client di controllo.
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — dashboard di controllo web con visualizzazione 3D multi-robot in tempo reale.
- **[HYDRA-UMC-SUITE](https://github.com/JuanenRac/HYDRA-UMC-SUITE)** — centro di comando sciame desktop (PySide6) per più server contemporaneamente, pacchettizzato come eseguibile standalone.
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — app di controllo nativa per Android con login biometrico e un companion Wear OS abbinato.
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — app di controllo per iOS/iPadOS (SwiftUI) con sincronizzazione WebSocket in tempo reale.
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — interfaccia touch nativa per il touchscreen DSI da 7" a bordo, incorporata direttamente nel CM5.
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — creatore/editor grafico desktop di URDF che invia i modelli finiti al catalogo di STUDIO.
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — editor desktop di modelli STL, che trasforma/sostituisce/rimuove/aggiunge veri pezzi nello stesso catalogo di modelli modificato anche da HYDRA-UMC-EDITOR-URDF.
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — barriera di coordinamento per flotte AGV/AMR tramite un publisher MQTT VDA 5050 (testato solo contro una flotta emulata).
- **[HYDRA-UMC-BRIDGE-CNC](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-CNC)** — coordinatore ad alto livello per celle CNC con accesso a stato/byte di controllo GRBL (testato solo contro un emulatore).
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — barriera di coordinamento per droidi con zampe/umanoidi, con un mittente di comandi per Boston Dynamics Spot (testato solo contro un emulatore).
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — coordinatore per celle laser che legge 3 segnali GPIO di chiave/involucro/interblocco (testato solo contro un chip simulato; non può armare né far partire un laser).
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — coordinatore ad alto livello sicuro per il flusso schede del pick-and-place OpenPnP.
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — barriera di coordinamento sicura per stampanti 3D Moonraker/Klipper, con comandi di lavoro reali e controllati.
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — coordinatore con un trasporto ROS 2 rclpy importato in modo lazy (non ancora eseguito contro un'installazione ROS 2).
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — barriera di coordinamento per UAV dotati di fotocamera, con un mittente di comandi MAVLink (testato solo contro un emulatore).

*Piattaforma Strumenti URTC*
- **[URTC](https://github.com/JuanenRac/URTC)** — firmware per la scheda fisica dell'Universal Robot Tool Controller, oltre 25 profili utensile su bus CAN.
- **[URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER)** — strumento desktop con GUI per il flashing delle schede URTC, CAN-OTA più SWD/JTAG a chip intero.
- **[URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER)** — strumento desktop di diagnostica CAN-bus dal vivo per schede URTC, un pannello per profilo utensile.
- **[URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO)** — alternativa basata su browser a URTC-TESTER tramite la Web Serial API, senza installazione locale.
- **[URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY)** — gateway davanti al bus CAN di URTC: elenco di identificatori consentiti, limite di frequenza e chiave di sessione; software provato su computer, non ancora su un bus reale.

*Nodo IA Cognitivo (Hailo-10)*
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — vera codifica/decodifica di token d'azione e generazione di traiettoria per un modello Vision-Language-Action.
- **[HYDRA-UMC-VOICE-UI](https://github.com/JuanenRac/HYDRA-UMC-VOICE-UI)** — vero front-end vocale (VAD + parser di intenti) con un relay verso Watch limitato e soggetto a conferma.
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — vera scomposizione dei task basata su regole e recupero semantico degli errori sui codici errore MCU.
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — vera ricerca documentale TF-IDF (solo libreria standard) sui documenti Markdown di questo ecosistema.
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — tecnico di manutenzione IA locale e con cancelli di policy per l'ecosistema stesso - osserva, diagnostica e propone correzioni; i due livelli di rischio più alti non sono deliberatamente ancora implementati.

*Orchestrazione e Sciame*
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — hub di integrazione con un vero contratto di health-report gRPC/Protobuf e una macchina a stati di missione.
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — vera coda di lavori basata su priorità con deduplicazione, su una vera API HTTP.
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — vero watchdog di salute della flotta basato su gRPC, con retry/backoff e rilevamento di discrepanza d'identità.
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — vero pianificatore di percorsi 3D basato su RRT, con vera validazione delle collisioni ostacolo/spazio di lavoro.
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — vera sincronizzazione di stato CRDT LWW-Element-Map, con property test per la convergenza multi-cella.

*Gemello Digitale e Simulazione*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — hub di integrazione per il motore di gemello digitale, con un vero contratto di sincronizzazione per compatibilità di versione.
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — router hardware-in-the-loop con un interblocco software di collisione tra simulazione e hardware reale (testato senza hardware reale).
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — vera cinematica diretta e validazione dei limiti articolari su un vero sottoinsieme URDF.
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — vero generatore procedurale di scene 2D con esportazione di annotazioni YOLO/COCO.

*Dati e Analisi*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — vero archivio di serie temporali basato su sqlite3, con una vera API HTTP di ingestione/query.
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — vero rilevatore di anomalie FFT + baseline statistica, con monitoraggio della deriva.
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — vero calcolo OEE/disponibilità sullo storico di DATALAKE, con esportazione CSV riproducibile.
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — vera pipeline di ingestione CAN/WebSocket verso DATALAKE, con deduplicazione per sequenza.

*Gateway Industriale*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — hub di integrazione che inoltra ai protocolli industriali, con un vero livello di allowlist dei comandi/backpressure.
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — vero spazio di indirizzi OPC-UA, verificato con una vera sessione client del protocollo binario.
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — vero broker MQTT con autenticazione opzionale per client e ACL sui topic.
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — veri endpoint XML `/probe` e `/current` di MTConnect, con output in modalità degradata.

*Strumenti Complementari e Operazioni dell'Ecosistema*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — pannelli Smart Summaries e Anomaly Highlighting su DATALAKE/ANOMALY-DETECTOR, con un fallback statistico onesto.
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — CLI di flotta con un vero e stabile contratto di exit-code, un client live reale della stessa API di HYDRA-UMC-SERVER.
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — app companion WearOS con schemi di avviso aptico e un relay vocale verso il telefono abbinato (non ancora eseguita su un orologio fisico).
- **[URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK)** — firmware per un rack di montaggio schede con decodifica reale dell'ID utensile e logica di preriscaldamento Smart Idle.
- **[URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL)** — firmware più un vero companion di visione Python per una testa utensile di ispezione termica/RGB.
- **[HYDRA-UMC-UPDATER](https://github.com/JuanenRac/HYDRA-UMC-UPDATER)** — strumento amministrativo desktop che scopre, clona e aggiorna ogni repository di questo ecosistema.
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** — strumento desktop Windows/Linux che costruisce un'immagine della CM5 pronta da scrivere, precaricata con le versioni più aggiornate dell'ecosistema, con configurazione di primo avvio Wi-Fi/utente/SSH in stile Raspberry Pi Imager.
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — coordinatore di incidenti di manutenzione: un ruolo edge a basso privilegio raccoglie uno snapshot di inventario/salute sanificato, un ruolo control-plane lo rende in sola lettura e chiede a un provider di IA di suggerire una diagnosi - non applica mai una patch né distribuisce nulla.
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — host di sviluppo riproducibile (Raspberry Pi 5 / CM5) che conserva il codice sorgente dell'ecosistema ed esegue attività delimitate di build/test tramite una coda durevole; un ruolo di sviluppo dedicato, esplicitamente distinto da un CM5 operativo.

## 📚 Documentazione

Dove leggere di più:

* **[docs/CLI_REFERENCE.md](docs/CLI_REFERENCE.md)** — ogni sottocomando (`family-status`, `pipeline-status`, `validate-frame`, `serve`) e ogni rotta dell'API JSON/HTTP, con output reale catturato.
* [Base di sicurezza dell'ecosistema](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [Modello delle minacce dell'ecosistema](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [Registro delle modifiche di questo repository](CHANGELOG.md)
* [Licenza di questo repository](LICENSE.md)

## 🤝 Contribuire e comunità

* Prima di una pull request esegui `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py` (oppure `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`): deve stampare `CI_VALIDATION=PASS`. Non eseguire `build.sh` né `build.bat` per questa verifica; compilare non è verificare.
* I otto README sono scritti da un'unica fonte in HYDRA-UMC-DOCS; non modificarli a mano. Cambia la fonte e riscrivili con `tools/make_readmes.py`.
* Non affermare in un README ciò che non è stato eseguito: scrivi «simulato» o «non provato su hardware» quando è la verità.
* Vedi [CONTRIBUTING.md](CONTRIBUTING.md), il [codice di condotta](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) e [SUPPORT.md](SUPPORT.md).

## 👤 AUTORE

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LICENZA

GPL-3.0-or-later - [LICENSE](LICENSE).
