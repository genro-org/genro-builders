# Contract changelog — genro-builders

Diff logico tra le versioni di `architecture-contract.md`. La versione più
recente è in testa. Il contratto in vigore descrive **lo stato d'arrivo**,
pulito e autoconsistente; questo file racconta **come ci si è arrivati**.

Le versioni superate vivono per intero in `roadmap/outdated_versions/`
(`architecture-contract-v0.3.md` … `-v0.8.0.md`, più l'addendum renderer
consolidato nel v0.8.0); ciascun header archiviato conserva il proprio
"cosa cambia" storico.

---

## Amendment v0.9.0 — 2026-12-13 (`DAT.5`: the builders never format a value)

Issue #72, owner decision of 2026-12-13. The data `mask` is removed: the
builders do not apply it to the resolved value. `_present_value` is
removed. On the Source node, `format`, `mask`, `locale`, `places` and
`dtype` are plain attributes; the consumer formats the value. `_wdg`
does not change.

**Why.** The builders are minimal and serve any hierarchy. The data is
only the value and can come from a database read. Format and mask live
in the Source, and the application that knows the display formats the
value.

---

## Emendamento v0.9.0 — 2026-09-29 (`HND`: il datastore ha una radice stabile)

Issue #37, decisione del 2026-09-29. Il datastore torna ad avere un
wrapper privato `_dataroot` con un solo nodo contenuto
`DATA_ROOT = "_root_"`, la stessa forma della source (`PAG.2`).
`builder.data` / `node.data` restano la Bag contenuto: path d'autore,
`setup`, pointer, `abs_datapath`, `set_relative_data` /
`get_relative_data` non cambiano. `get_subbuilder` propaga al
sub-builder la Bag contenuto e il wrapper. Il builder non espone API di
subscription; il nodo contenuto non si sostituisce mai.

**Perché.** Il datastore deve essere un albero, non una foresta: senza
wrapper nessun nodo rappresenta l'insieme dei dati. Chi porta il
datastore fuori dal builder si iscrive una volta sul wrapper.

**Fuori da questo emendamento.** `parent=` / `data=` alla costruzione e
`setup` eseguito solo dal proprietario dei dati restano per dopo. Il
rename di `data` in `_data` (issue #42) è abbandonato.

Storia: `_dataroot["main"]` era stato introdotto in `82f4630`
(2026-05-26), segmentato per builder in `a9c3a06` (2026-06-08) e reso
piatto in `2f48b4a` (2026-07-26).

## Emendamento v0.9.0 — 2026-07-29 (`BLD.2`: subbuilder per riferimento di parametro)

`_meta['subbuilder']` acquisisce la seconda forma `kwarg:attr`: la
grammatica del sottoalbero non è fissata nel dialetto host ma arriva da
un oggetto che la ricetta passa al call-site (`application(code=,
app=ShopApp)` → il sottoalbero segue `ShopApp.grammar`). La classe
referenziata è un mixin di grammatica; il core fabbrica e memoizza la
classe builder per classe-grammatica; kwarg assente = nessuno switch
(foglia); errori rumorosi alla riga della ricetta. È il primitivo su cui
si costruiranno i dialetti di configurazione. Il documento di grammatica
esporta il riferimento verbatim senza promessa di ricostruzione
(GRAMMAR_FORMAT §4, nota v1.x).

Contestualmente BLD.2 è stata sanata in due punti stantii: il titolo
parlava ancora di un «decoratore dedicato `@subbuilder`» (il sub-builder
è da tempo un normale `@element` marcato in `_meta`, come documenta
GRAMMAR_FORMAT) e la propagazione citava l'«handler del padre», uscito
con il ritiro di `HND`: propaga il DATASTORE. Aggiunto inoltre al
confine letterale: il tag dell'involucro appartiene al dialetto host —
la grammatica montata non deve dichiararlo e non impone nulla ai figli
attraverso di esso.

Passata di precisione in giornata: «foglia» era sovradichiarato —
nessuno switch ≠ foglia, l'involucro è trasparente alla containment —
e la clausola ora dichiara anche il ramo builder-usato-as-is (classe
già `BuilderBase`: nessuna fabbricazione, guard «classe senza
elementi» solo sul percorso di fabbricazione).

## Errata v0.9.0 — 2026-07-29 (`RX.1`: il `target_id` non esce)

`RX.1` enumerava il `target_id` fra ciò che esce con la v0.9.0,
contraddicendo «Identità per seriale» (emendamento 2026-07-26: *il
seriale resta come identità d'elemento su richiesta*) e il codice, dove
è vivo e testato. Riformulato: esce il protocollo di patch che lo
consumava, non il seriale. Nessun cambiamento di sostanza.

## Emendamento v0.9.0 — 2026-07-27 (`HND` e `APP` RITIRATE: via l'handler)

`BuilderHandler` è rimosso. Il datastore è del builder.

**Perché.** Metà dell'handler era `pointer_map` più i tre metodi che la
mantenevano: inerti senza Application e **senza consumatore**, perché il
consumatore è il motore reattivo, al terzo o quarto tentativo senza
esito. L'altra metà era una Bag e un hook `setup` — cose che il builder ha
già. Restava un oggetto da costruire e legare per ottenere una Bag, e un
`add_builder` il cui nome mentiva sulla cardinalità (accettava un solo
builder e sollevava al secondo, residuo del multibuilder).

**È una deroga deliberata** alla regola "non eliminare scaffolding
predisposto": lì la condizione era *verificare l'intento*, e qui l'intento
non è verificabile perché il disegno non esiste. Meglio uno statico
minimo che infrastruttura che vincola il prossimo disegno a una forma
pensata per i tentativi precedenti.

**Cosa esce**: `BuilderHandler` (file intero), `add_builder`,
`pointer_map` + `_register_path`/`_unregister_pointer`/`_update_pointer_map`,
l'Application, la subscribe della source armata in `create()` con i suoi
gestori (`_on_source_event`, `_on_upd_value`, `_on_upd_attrs`,
`_value_nature`, `on_source_change`), `_is_reactive`, e sul nodo le
property `handler`/`data_handler` con lo slot `_handler`.

**Cosa lo sostituisce, e legge meglio**: `builder.data` è IL datastore;
**`node.data`** lo raggiunge da qualunque nodo risalendo al builder —
stesso nome a ogni livello, e funziona anche su un albero staccato, che il
vecchio `node.handler` non poteva (là era `None`, e `data_handler` faceva
due tentativi per aggirarlo). `get_subbuilder` propaga il datastore invece
dell'handler; `target_id` distingue un nodo di documento da uno
d'espansione chiedendo se la radice del suo albero è il `_sourceroot` del
builder, senza slot né handler.

**Misurato**: `base.py` + `source_bag.py` + l'handler da 1891 a 1627
righe (**-264**) e un file in meno. L'output del render **non cambia di un
byte** — `test_examples.py` confronta il committato.

**Non escono** `get_relative_data`/`set_relative_data` né le macro
`SET`/`GET`/`PUT`/`FIRE`, `fired` e `reason` compresi: non sono
scaffolding reattivo, i flag viaggiano nella pipeline di subscribe di
`genro_bag` e **niente in questo pacchetto agisce su di essi**.

`DAT.2` conserva il *principio* della registrazione alla lettura (che il
motore reattivo riprenderà) dichiarando uscito il codice. `RX.3` diventa
una clausola ritirata. Il codice rimosso e dove ripescarlo:
**`roadmap/reactivity/removed-machinery.md`** — la traccia è git, non un
`attic/`: uno sha è esatto per sempre, una copia invecchia in silenzio.

---

## Emendamento v0.9.0 — 2026-07-27 (`RX.5`: due motori, non un render mode)

`RX.5` prescriveva il *come*: una **compiled bag** emessa da un render
mode `livehtml`, con `html` che emette chunk di testo e `livehtml` dict.
La prescrizione cade; la motivazione resta.

**Cosa resta vero.** Senza reattività la source è una ricetta e
l'espansione effimera è corretta (`CMP.7`). Con reattività serve un terzo
oggetto fra ricetta e piatto — una struttura materializzata dove le righe
esistono come entità indirizzabili. Sul filo passano **mutazioni di bag**
(`ins`/`upd`/`del` su un path), non operazioni DOM, ed è così che `id`
esce dal core in modo strutturale: una mutazione indirizza un path, che
ogni nodo ha.

**Cosa cambia.** Il reattivo NON è il motore statico con un render mode
in più: è un **ridisegno separato**, libero di avere la sua discesa
dell'albero. Il costo accettato sono due implementazioni del "come un
albero diventa output"; la grammatica resta UNA, perché è il vocabolario
dell'autore e una pagina deve poter passare da un mondo all'altro.

Ne segue che i **data-element divergono nel regime**: lo statico li
esegue al `create()` (`DAT.4` — è l'unico che può, non c'è browser
dall'altra parte), il reattivo li **trasporta** perché sono widget e chi
esegue è il browser. La regola dell'emendamento precedente resta valida
dov'è nata, cioè nello statico.

Direzioni registrate come aperte, nessuna decisa: l'espansione
materializzata nella source come valore di un resolver del `Bag` (con il
precedente `GnrDomSrc.remote` del legacy); un **compiler** come oggetto
separato analogo al renderer, che scende dall'alto perché un albero di
oggetti vivi ha bisogno del padre prima dei figli — e serve anche a
genro-sql; se i pointer restino simbolici nella struttura e si attualizzino
alla consegna.

Nota di prosa: i riferimenti a "compiled bag" nelle altre clausole
diventano "motore reattivo" — dicevano *quando* (arriva con `RX.5`), non
*come*, quindi restano valide col nome cambiato.

---

## Emendamento v0.9.0 — 2026-07-27 (`PAG.4` in due passi, `PAG.7` `validate_source`)

Due cose che stavano nello stesso metodo si separano.

**Il risultato del walk aveva un nome per due righe.** In
`BuilderBase.render`, `result` nasceva dalla camminata e moriva nel
`finalize` della riga dopo: una locale. Conseguenze misurate: due
destinazioni per lo stesso documento costavano **due camminate**, e non
esisteva niente su cui appoggiare un confronto fra un render e il
precedente — cioè la base del render parziale (`RX.5`). Ora la camminata
è `materialize(mode, **opts)`, che conserva in `materialized[mode]` (dict
sul builder, indicizzato per modo, simmetrico a `_default_targets[mode]`)
e restituisce; `finalize` consegna. `render` li compone e **non cambia
firma pubblica** a parte `validate`: ogni esempio e ogni test continua a
chiamarla come prima.

**Il render validava.** `render(validate=True)` era il default, e il
walk chiamava `_validate_sub_tags` + `_get_schema_info` su **ogni nodo di
ogni render** — anche con `validate=False`, perché il flag spegneva solo
il `raise`, non la raccolta in `renderer.incomplete`. Un metodo che
renderizza *e* valida è codice brutto: il nome dichiara un compito, il
corpo ne fa due, e il secondo lo pagavano tutti sempre. La verifica
diventa `validate_source()` (`PAG.7`): **riporta** `(fullpath, [tag
mancanti])`, non solleva, e costa una camminata solo quando la chiami.
`renderer.incomplete` e il parametro `validate` sono rimossi.

Uno spostamento di copertura da dichiarare: la validazione nel walk vedeva
l'**espansione** dei component, perché camminava il render.
`validate_source` cammina la source, dove un component è il singolo nodo
che l'autore ha scritto. La domanda sul risultato effettivo è
`validate_materialized(mode)`, che arriva col modo di render che emette
dati: su una lista di chunk di testo non c'è nulla da validare. Nel
frattempo `validate_source` verifica ogni nodo contro la grammatica del
**proprio** builder (sottoalberi sub-builder inclusi) riusando
`require_sub_tag_validation`, che già esentava data-element, involucri e
component.

`_validate_sub_tags` **non è stata toccata**: continua a servire i massimi
all'inserimento. Resta annotato che fa due compiti in un metodo — alza sui
massimi e restituisce i minimi mancanti — smell aperto, da sciogliere a
parte.

Fuori da questo emendamento: il render mode che emette dati e la
decisione se `materialized[mode]` sia un dict nudo o un oggetto con classe
propria (composizione, accesso per path, diff). Questo passo prepara il
core.

---

## Emendamento v0.9.0 — 2026-07-27 (`DAT.4`: calcola-poi-renderizza, `_on_start` rimosso)

La v0.9.0 aveva lasciato i data-element a metà strada. `dataFormula` e
`dataController` calcolavano **solo** se marcati `_on_start=True`, e il
renderer emetteva un `UserWarning` su ognuno che incontrava in un
documento non reattivo. Due difetti, misurati:

1. Il warning **non consultava `_on_start`**: si accendeva anche su una
   formula che aveva calcolato regolarmente. Nella suite si accendeva in 3
   punti — i due esempi canonici di `with_logic/` e un test — e **tutti e
   tre erano falsi positivi**: pagine corrette, valore giusto nell'HTML,
   con un avviso che consigliava di correggere ciò che era già a posto.
2. Il flag era diventato **obbligatorio per ottenere il default**. Se in
   statico l'unico regime possibile è "calcola una volta", chiedere di
   dichiararlo ogni volta è cerimonia: la pagina senza flag non era
   "dormiente in attesa della cascata", era semplicemente rotta in
   silenzio (dato mai scritto).

La regola diventa una sola: **tutti** i data-element calcolano al
`create()`, una volta, in **ordine di documento**. `_on_start` è rimosso
dalle firme, quindi passarlo è un errore di validazione, non un no-op — la
scelta è deliberata: era usato in 8 punti interni, tutti aggiornati.

Il guadagno non è solo cosmetico. Poiché il calcolo è **completo prima**
che il render inizi, un nodo può leggere un valore che un data-element
scrive più in BASSO nella pagina — cosa che l'alternativa scartata
(calcolare nel renderer, man mano che i nodi si incontrano) avrebbe reso
impossibile, oltre a rendere `render()` impuro: scriverebbe nel datastore,
e due render non darebbero lo stesso risultato. Il prezzo accettato è
**una passata sola, nessun ricalcolo**: una formula che dipende da una
successiva legge il valore precedente, in silenzio. Ordinare i calcoli è
dell'autore; l'ordinamento per dipendenze è motore reattivo, cioè
`RX.5` — la compiled bag.

Verifica: i 4 esempi di `with_logic/` producono output **byte-identico** a
prima, 313 test verdi, e la suite passa da 10 warning a zero.

---

## v0.9.0 — 2026-07-26 (static first: handler piatto, reattività alla compiled bag)

La svolta non è una rimozione, è una **diagnosi**. Il piano di lavoro
partiva per togliere ~1000 righe di macchinario di patch e aprire il
"gate D9" (far registrare in `pointer_map` i pointer interni a
un'espansione `iterate`). Misurandolo è emersa la contraddizione: con
`iterate` i nodi ripetuti **non esistono** — la source tiene la ricetta,
gli N blocchi sono un fatto del render, gettato dopo l'uso. Registrarne i
pointer voleva dire o mettere in mappa riferimenti a nodi morti, o
innestare l'espansione nella source, cioè materializzare come struttura
ciò che il modello definisce come output. E
`roadmap/render-architecture.md` §4 documentava l'espansione effimera
come **voluta**.

Quindi l'apparato che si voleva togliere non era reattività mal
collocata: era il **surrogato di una struttura che non esisteva**, che
ricostruiva a posteriori l'identità che un albero materializzato avrebbe
avuto gratis. La risposta non sta dentro `iterate` ma in un terzo oggetto
fra ricetta e piatto: una **compiled bag**, emessa da un render mode
`livehtml` (`RX.5`), dove le righe esistono come entità indirizzabili con
fullpath propri senza toccare la source. Il gate D9 resta chiuso: la
domanda "i nodi dell'espansione esistono?" ha risposta diversa sui due
lati, e quella è la soluzione. Per l'HTML con renderer JS, poi, Python non
ha bisogno di reattività: la compiled bag vive già dall'altro capo del
filo (il DOM guidato da `genro-dom-js` su `bag-js`) — Python stava
duplicando, male, una macchina che il client ha già.

**Handler riscritto, non sfoltito** (`HND.1`-`HND.5`). Il file dichiarava
nel docstring "fornisce i dati e traccia chi legge cosa"; sotto teneva
anche motore reattivo, coda formule, motore di regole, corsia lazy ed
economia delle patch. Riga 7 diceva "non è un render engine", riga 48
decideva quando N patch di riga coalizzano in un replace di contenitore.
Sottrarre lasciava un residuo, riscrivere ha dato il file che il docstring
descrive: **1148 → 129 righe**, in `builder/builder_handler.py` (il modulo
prende il nome della classe). Fuori: `live()` e il suo `RLock`,
`activate()`, `add_render_path`/`render_nodes`/`_optimize_render`, le
regole di riga, la coda delle formule, i sei metodi `lazy_*`,
`record_removed_id`. Dentro: dati, montaggio, `setup`, `pointer_map`.

**Datastore piatto** (`HND.2`, `HND.3`, `DAT.2`, `PAG.1`, `PAG.2`). Il
multibuilder esce con la reattività, per misura: di ~100 call site di
`add_builder`, **esattamente uno** montava più di un builder, e ws-web ne
monta uno per pagina per connessione. Il segmento `_` condiviso e il
multibuilder erano la stessa feature — un segmento condiviso non
significa nulla senza più builder con cui condividerlo — e sono usciti
insieme. Conseguenza più visibile all'utente: un path assoluto perde il
segmento iniziale (`main.field` → `field`) e la forma `volume:field`
scompare. Il pass-through dei kwargs-pointer (`CMP.4`) non ne ha bisogno:
un path assoluto è context-free da sé, perché non inizia con `.` e
sopravvive al rientro in `abs_datapath` su un nodo d'espansione.

**`dataFormula` e `dataController`: dichiarabili, inerti, segnalati**
(`DAT.4`). Ricalcolano su cambio dato, e senza cascata il loro "dopo" non
esiste. Decisione dell'utente in sessione: non toglierli e non farne un
errore — restano in grammatica e il renderer emette un `UserWarning`
quando ne incontra uno su documento non reattivo. La ragione è d'autore:
*"così posso prima provare non reattivo e poi passare al reattivo"* — la
stessa pagina si scrive una volta, si prova statica, si monta reattiva
senza toccare una riga. Marcati `_on_start=True` calcolano al `create()`.
`data_logic` / `_build_data_logic` / `_resolve_logic_func` restano
intatti: sono la macchina che `RX.5` riprenderà, e ora hanno la loro
prima copertura diretta (`tests/test_data_logic.py`) — la fixture che
avrebbe dovuto coprirli era doppiamente morta (nessuno la importava, e
importava `HtmlBuilderHandler`, classe inesistente).

**`CMP.7` riscritta** (142 → 50 righe): resta ciò che è vero — l'espansione
effimera, corretta proprio perché nulla deve raggiungerla — ed escono
identità derivata, mappa dei figli virtuali, patch di riga e di cella,
catalogo campo→ordinale, purge indicizzato, corsia lazy, motore a
coordinate. I **numeri di performance sono conservati** perché sono la
baseline di chi costruirà il grid data-widget e la compiled bag: coda
formule (broadcast 1500 righe 2,9s → 113ms), purge indicizzato (15,8M di
`startswith` a 1500 righe, 36M su broadcast a 3000; primo paint lineare
puro, ~2,1 ms/riga), e il costo residuo (body per riga + HTML intero sul
filo, 3,7MB a 3000 righe con client innocente: parse 56ms, layout 340ms).

**`target_id` resta**, l'identità derivata no. Il seriale per documento
serve ancora a `include_datapath`, che è opzione di render anche statica;
cade la catena `<base>.<label>....<ordinale>`, e nella compiled bag al suo
posto c'è un **path**, che ogni nodo di bag ha per costruzione — così `id`
esce dal core in modo strutturale, non come effetto collaterale.

Conseguenza accettata: **Python non ha reattività fine** finché la
compiled bag non esiste. L'apparato è depositato integralmente in
`genro-ws-web@c88c6e6` (`attic/partial-render/`), la cui specifica di
ricostruzione resta `roadmap/render-layer-html-ws.md` — valida per il
deposito, non come specifica per Python. Cancellati da qui: i 20 esempi
`reactive/`, `with_data/03_common_segment`, tre moduli di test del
protocollo di patch e la fixture morta. Suite: **306 verdi** (prima 7
rossi / 350 verdi — i rossi erano esempi reattivi e un test di patch, ora
cancellati: nulla è stato "riparato", il soggetto è venuto meno).
Copertura 83% → 84%, mypy 49 → 22 findings.

Nota d'igiene rilevata durante il passaggio: il contratto citava ancora
`contrib/ws_live` come implementazione di riferimento dell'Application,
migrata in genro-ws-web col commit `6d3002a` — riferimento stantio,
corretto in `APP`.

## v0.8.0 — emendamento del 2026-06-12 notte (purge writeback indicizzato)

Chiude il residuo (2) di CMP.7. Profilato il primo paint (spike
headless sulla scale grid reale): i calcoli sono innocenti (create =
0,07s a 3000 righe), il client pure (parse 3,7MB = 56ms, layout =
340ms) — il tempo era TUTTO nel render server (9,2s a 3000), e un
terzo era la scansione quadratica della wmap a ogni riespansione
(15,8M di `startswith` a 1500 righe). Fix come da design: mappa
piatta intatta (i consumatori risolvono per id), accanto un indice a
segmenti (`_writeback_index`) — `_writeback_add` registra nei due,
`_purge_writeback_prefix` (unificato: riespansione e row_del) poppa
il sottoalbero del prefisso e cancella esattamente quelle chiavi.
Primo paint: 9,23s → 6,20s a 3000, scaling 750/1500/3000 ora
lineare puro (×2,02/×2,01). Il residuo che resta è la costante
lineare (body per riga + HTML intero sul filo) — direzioni nominate
a contratto: riempimento a chunk (percezione), grid data-widget
(costo).

## v0.8.0 — emendamento del 2026-06-12 notte (coda delle formule con dedup)

Chiude il residuo (1) di CMP.7 (profilato la sera stessa: i lettori
di pagina eseguivano per EVENTO — una sola grand formula portava il
broadcast 1500 righe da 113ms a 2,9s). Design dell'utente: "ogni
formula non esegue ma si accoda in una lista evitando duplicazioni".
Dentro la sezione live le **formule si accodano** (FIFO, dedup sui
pendenti, chiave `(spec, riga)` per le regole component / nodo per i
data-element di pagina, un'unica coda), il **drain corre all'uscita
outermost PRIMA del flush dei render**; il riaccodo dopo l'esecuzione
è permesso (nuovo input nel drain — il dedup è solo sui pendenti).
FIFO = strati: in `_on_data_event` le regole component si accodano
PRIMA dei lettori di pagina, così il grand total esegue per ultimo,
sullo stato assestato — UNA volta per flush. I **controller restano
sincroni** (payload FIRE non persistente + semantica di comando:
due comandi = due esecuzioni). Guardia riga-morta anche nel drain
(la riga può morire tra accodamento e drain). Backstop
`FORMULA_REQUEUE_LIMIT=50` per chiave → errore esplicito col nome
della regola. È il ritorno al design originale della cascata (coda
FIFO, anti-loop, backstop) che l'implementazione aveva scorciato in
profondità. Esempio: `reactive/17_formula_queue`.

---

## v0.8.0 — emendamento del 2026-06-12 notte (motore regole a coordinate)

Diagnosi dell'utente a monte: "chiedersi chi mi legge è inutile" — il
modello a coordinate (àncora → riga → campo, ricorsivo per gli
annidati). Il catalogo per-riga (`expansion_logic`: 12.000 voci a
3000 righe, scansione integrale a ogni scrittura) ERA l'errore di
partenza: la regola è la stessa per ogni riga, materializzarla N
volte costringeva all'appello. Ora: **RuleSpec template
per-component** (binding residualizzati, func risolta alla
registrazione), dispatch per scomposizione del path (hit di
dizionario per prefisso, indice by-field, label = contesto di
esecuzione), binding condivisi come uniche voci assolute (uno spec ×
le righe vive), **RowContext** per i controller (il nodo trattenuto
risolverebbe contro la riga di registrazione), guardia
riga-morta = check di esistenza (sostituisce il purge eager
dell'emendamento del mattino: i template non appartengono alle
righe). Catalogo e costo per evento indipendenti da N.

Misure: broadcast headless 1500 righe 1560ms → **113ms** (14×). Live
a 3000: 36,5s → 24,9s soltanto — profilata la cipolla successiva: i
**lettori di pagina eseguono per evento, non per flush** (un grand
total `^rows` ricalcola N volte O(N) ciascuna: una formula = 113ms →
2,9s a 1500). Registrato a contratto come residuo con direzione
(differire i data-element di pagina al flush, come il micro-batch
legacy); decisione di semantica aperta.

---

## v0.8.0 — emendamento del 2026-06-12 sera (patch di cella: {id, value} anche in discesa)

Annotazione dell'utente a monte: "dovremmo immaginare di inviare solo
delle celle nel caso di ricalcolo su grid grosse". Implementato: la
classificazione scende alla FOGLIA (`cell_upd` con residuo `field`),
il walk di registrazione costruisce il catalogo per-component campo →
ordinale (valore-pointer puro = testo; attributo value = input) e il
flush spedisce op di solo valore (`text`/`attr`) lette dallo store —
niente body, niente render, niente ri-registrazione. Il filo porta
{id, value} in ENTRAMBI i versi. Le celle non coalizzano mai (il
broadcast = N patch minuscole); `CELLS_PER_ROW_LIMIT` collassa la
riga quasi-tutta-riscritta nel suo replace. Fallback al replace di
riga per le foglie fuori catalogo. Esempio 15 riallineato (edit = 3
patch-valore con oracolo; flood = N op `text`); applier di test e
client (genro.js) imparano le due op, con sovranità del controllo a
fuoco.

Scoperta di misura: il broadcast a 3000 righe NON migliora (~36s) —
profilato: il collo è il matching di `_execute_expansion_logic`
(scansione dell'intero catalogo a ogni scrittura: 2.76M `startswith`
a 1500 righe), non il render. Residuo nominato a contratto; fix
progettato: indici al posto delle scansioni (prossima fetta).

---

## v0.8.0 — emendamento del 2026-06-12 (patch per-riga delle espansioni)

Il "per ora" di CMP.7 cade: l'unità di patch delle espansioni iterate
non è più il contenitore ma la SINGOLA riga, indirizzata per identità
derivata (`base.label.1` — l'ordinale 1 è il primo elemento del
body). Classificazione per riga in `_on_data_event` (aritmetica dei
path contro l'àncora; `row_upd`/`row_ins`/`row_del`), voci di coda
`RenderEntry(kind, path, label)`, netting per (path, label) e
coalescenza per densità (`ROW_COALESCE_LIMIT`: il broadcast del
binding condiviso resta UN replace di contenitore). Il frammento esce
da `render_expansion_block` — l'`expand()` del walk promosso a
metodo condiviso (`_expansion_inputs` + `_expand_block`): stessa
strada, l'oracolo dell'esempio 15 impone la non-divergenza dal render
totale. Insert ancorato alla riga successiva nell'ordine della busta;
remove per puro calcolo con purge writeback della riga morta.

Misure (ws-web scale demos, edit di una riga): 300 righe 668ms →
41ms; 3000 righe 30.2s → 88ms (add: 32.9s → 29ms; insert mid: 92ms).
Residuo noto: il re-render COMPLETO del blocco (coalescenza, primo
paint) paga ancora la ri-registrazione quadratica per-riga (scan
della mappa per ogni riga) — fix noto: purge indicizzato per
prefisso.

Companion ws-web: gesto "inserisci sopra questa riga" (FIRE per-riga
con label + `node_position='<label'` della busta: l'identità non è
la posizione), skin gnr-grid con footer sticky e colonna pinnata.

---

## v0.8.0 — emendamento del 2026-06-11, quarta fetta (comando di pagina: la corsia FIRE del filo)

Nato dal task "+/− righe sulla fattura": un click che esegue logica
server con parametri. Decisione: nessuna route nuova — il comando
resta sul filo `{id, value}` come **quarta corsia** del mutate. Il
nodo dichiara `data-fire-pointer` (topic) ed eventualmente
`data-fire-value` (messaggio); il server fira il path (`_fired`, mai
persistito): il datastore è il bus messaggi, il sottoscrittore è un
`data_controller` canonico che esegue l'op strutturale sullo store.
Regola ibrida del payload: nodo → client → `True`; set+fire sullo
stesso nodo = errore d'autore. La writeback map accoglie anche i
click target (`data-set-pointer`/`data-fire-pointer`): il "−" per
riga ha id derivato e porta la label come messaggio baked.

### Nuovo — la cancellazione uccide le regole ancorate (CMP.7, row logic)

Scoperto dallo spike: il `pop` di una riga faceva RISORGERE la riga —
l'evento `del` matchava i binding delle regole della riga morta
("trigger sotto il path mutato"), la regola eseguiva e la sua
scrittura di destination autocreava il path. Semantica fissata: su
`del` l'handler purga (eager, prima dell'esecuzione) ogni regola il
cui ÀNCORA sta al path cancellato o sotto; il criterio è l'àncora,
non il trigger (una regola d'altra riga che legge sotto il path morto
continua a ricalcolare). Eager perché attendere la riespansione
lascerebbe regole stantie vive per il resto della cascata (un binding
condiviso — il cambio in testata — risusciterebbe la riga).

Validazione: esempio `reactive/14_page_command` (assert su id derivati
dei bottoni, del/add con regole vive sulla riga nuova, non-resurrezione
sotto binding condiviso, FIRE non persistito); demo live `invoice` in
genro-ws-web verificata in browser con uso umano concorrente.

---

## v0.8.0 — emendamento del 2026-06-11, terza fetta (row logic: le regole delle righe sono regole di mutazione)

La logica dati dichiarata nei body dei component (per-riga negli
iterate) prende vita — con una decisione di modello netta: **il
documento caricato è fidato** (la fattura arriva coi totali giusti),
quindi il render non calcola MAI; la regola scatta solo alla
mutazione. `_on_start`/`data_setter` in un'espansione → errore
esplicito. Catalogazione nel walk di registrazione
(`handler.expansion_logic`: binding risolto → nodo-regola, purge per
prefisso), esecuzione nella cascata eventi; regola universale: una
riga ricalcola sse il path mutato è tra i SUOI binding risolti —
binding di riga = una riga, binding condiviso (cambio in testata) =
tutte, annidati scopati dalla risoluzione stessa. Companion:
``SourceBagNode.data_handler`` (accesso dati dei nodi d'espansione
via builder; il gate D9 su ``handler`` non si tocca). Validato a
scala: singolo, annidato, iterato + testata→righe, iterati annidati
con testata di gruppo (esempio reactive/13_row_logic).

---

## v0.8.0 — emendamento del 2026-06-11 sera (identità derivata delle espansioni, mappa dei figli virtuali)

Nato dal design del write-back sicuro (le mutazioni dal client devono
risolversi sul server, non fidarsi del filo) e validato con una scala
di prove: component semplice, annidato, iterato su store, iterati
annidati.

### Evoluto — identità delle espansioni (Premessa, CMP.7)

Prima: "le espansioni non hanno identità" (D9), sostituzione del
contenitore come unica unità. Ora: le espansioni non ricevono MAI un
seriale proprio (il principio di D9 resta: reincarnano, nessun
contatore che gira), ma hanno **identità derivata e deterministica**:
`base.label....ordinale` — base = id del nodo component (seriale o
d'autore), label = identità delle righe negli store attraversati,
ordinale = ordine di costruzione del body. Solo render reattivo.

### Implementato — mappa dei figli virtuali, lato write-back (CMP.7)

Il candidato di CMP.7 promosso a meccanica: al render reattivo
dell'espansione gli id derivati vanno sul DOM e i nodi SCRIVIBILI
(pointer su `value`/`checked`) entrano in `builder._writeback_map`.
Il nodo trattenuto è la sede unica di tipizzazione (dtype),
validazione (`validate_*`) e destinazione (pointer → abs_datapath):
il mutate risolve l'id e legge tutto dal nodo — il filo porta solo
`{id, valore}`. Conseguenze: niente più path/dtype dal client
(l'iniezione muore alla radice), la collisione "due widget sullo
stesso path con regole diverse" si dissolve (l'id dice in quale
widget l'utente ha digitato — semantica legacy), e `id` su un
component è macchinario di catena consumato (mai un kwarg del body).
Le patch per-riga sulla stessa identità restano al filone RX.

---

## v0.8.0 — emendamento del 2026-06-11 (identità seriale, op strutturali, `@container`)

Tre cose, tutte figlie della stessa giornata di lavoro (op strutturali
della busta + decisione sulla collezione widget):

### Corretto — identità per seriale (Premessa)

"Identità per path" (l'id DOM = path del nodo generante) è sostituita
da **identità per seriale** (`target_id`: `n1`, `n2`, ... per
documento, assegnato alla prima emissione, slot sul nodo). Ragione: con
le op strutturali (`insert`/`remove`) il path NON è un'identità — un
insert non slitta i path (label-based) ma l'indirizzabilità richiede
id su OGNI elemento, e a quel punto il seriale è più corto, legato
all'oggetto e immune per costruzione a qualunque riorganizzazione. Il
trade-off Hotwire (sostituzione di contenitore) resta solo come unità
per le espansioni component. Implementato (busta
`replace`/`insert`/`remove` con ancora `before`, optimizer di netting,
oracolo esteso, esempio `reactive/11`).

### Aggiunto — `CMP.9 @container`; l'area diventa "Component e Container"

Secondo cittadino dell'area: il pezzo riusabile che **genera source
alla chiamata** (body una volta, nodi veri con `target_id`, riempibile
dal chiamante; ritorna l'handle che sceglie il body). Discriminante a
contratto: riempibile → container, autosufficiente/data-driven →
component. **`@struct_method` pensionato come nome**, parità legacy
conservata sotto `@container`. Glossario e PARTE III aggiornati.

### Corretto — `CMP.4`: pass-through dei kwargs-pointer

I kwargs della chiamata saturavano la firma del body SEMPRE risolti: il
pointer veniva consumato prima del body e l'input dell'espansione
usciva con un letterale — muto al write-back (nessun
`data-value-pointer`, nessun id, nodo emittente già morto: l'indirizzo
esisteva per un solo istante, alla risoluzione). Corretto: un kwarg il
cui crudo è un pointer REATTIVO passa al body come pointer
assolutizzato (`^volume:rest`, context-free perché l'albero-espansione
è staccato); si risolve al render del nodo finale, come un pointer a
mano, ed emette il gancio. Display identico (la risoluzione si sposta
di un gradino, D9 invariato: niente registrazione nell'espansione).
Prerequisito della collezione widget (`HtmlComponentsBase`) e della
futura mappa dei figli virtuali (write-back id-based + per-riga,
`CMP.7`).

### Corretto — `CMP.7` (per-riga) e stato del codice

`CMP.7` prometteva "id DOM = path del component + label": superato
dall'identità seriale — le espansioni non portano `target_id`
(reincarnano), lo schema d'identità per-riga è rimandato al filone RX.
Lo "stato del codice" in testa registra component e render parziale
come implementati.

---

## v0.8.0 — correzione del 2026-06-10 (stessa giornata del bump)

`BAG.4`/`PAG.5` dichiaravano l'unicità di `node_id` "per builder, il
sub-builder ha il suo namespace". Era una finzione mai esistita nel
funzionamento reale: la source del sub-builder è vuota per costruzione
(il check non vi trovava mai nulla → duplicati silenziosi nei
sottoalberi svg), mentre il lookup di pagina e i pointer simbolici
attraversano i confini di dialetto. Corretto in-place: **unicità per
documento, garantita dal root builder**; i sub-builder sono grammatica
senza identità propria, un'istanza per ospite per dialetto cached sul
builder ospite (pattern della cache dei renderer). Implementazione nel
branch `refactor/grammar-dispatch` insieme all'unificazione del
dispatch bag/nodo (wrapper unico di creazione).

---

## v0.7.0 → v0.8.0 (2026-06-10)

Bump **strutturale**: il refactor multibuilder (2026-06-08/09) ha spostato
l'engine dall'handler al builder; il v0.8.0 riallinea il contratto e mette
a verbale le decisioni della sessione di audit/pulizia e il design dei
component. Consolida anche l'addendum renderer del 2026-06-03 (archiviato
in `outdated_versions/contract-addendum-renderer-v0.7.md`).

### Riorganizzato — aree

- Nasce **`PAG`** (il builder come documento/pagina): `name` di mount sul
  builder, source sotto `SOURCE_ROOT = "_root_"`, `create()` =
  setup+main+primo calcolo, `render(mode, target, validate)` con minimi di
  cardinalità nel walk, `node_by_id` per-builder, **`@slot(node_id)`**
  promosso cittadino di prima classe (`PAG.6`, da implementare).
- **`HND` ridefinita**: l'handler è la sorgente dati multibuilder
  (`_dataroot` segmentato + `_` comune, `add_builder(*builders)` monta per
  `builder.name`, `activate()`), non un engine, non si sottoclassa. I
  **preset** (`HtmlBuilderHandler` & co.) escono dal contratto (non
  esistono nel codice; "preset sì/no" è discussione aperta).
- **`SUITE` eliminata**: dissolta nel multibuilder.
- Nascono **`APP`** (Application: live presuppone App, da formalizzare),
  **`CMP`** (component, design completo `roadmap/component-design.md`:
  nodo nominato, espansione effimera a render-time, `iterate`/`value`,
  nessuna validazione, reattività per aritmetica dei path, componibilità
  frattale) e **`RND`** (walk universale, dispatch per-nodo sul dialetto
  del nodo, confine subbuilder letterale, note HTML: booleani per
  presenza, escape `style`, niente auto-px).
- **Premessa**: i **tre scenari** (senza dati / con dati / con live)
  sostituiscono S1-S7 come asse primario; messi a verbale **"mai runtime
  misto"** (un linguaggio, due interpreti, golden test cross-runtime) e
  **identità per path** (server autoritativo, id DOM = path del nodo).

### Riconcettualizzato — pointer (`DAT.2`)

La `pointer_map` non si popola più a priori (`register_pointer` in
`create()` eliminato): **registrazione alla lettura** — `runtime_values`
registra ogni `^` mentre lo legge, `=` non registra. Invariante: il primo
render chiude l'avviamento (per questo `activate()` rende prima di armare
la subscribe dei dati). Asimmetria: add = effetto del render, remove =
azione esplicita su mutazione della source.

### Aggiunto

- **`DAT.5`** presentazione lato dati (`mask` col vocabolario legacy,
  `_wdg` che vince sulla ricetta); **`DAT.6`** template inputs consumati.
- **`BLD.4`** grammatica severa (`sub_tags` sconosciuto → `ValueError` a
  definizione classe).
- **`RX.1` riscritta**: `live()` è LA sezione critica di mutazione (RLock
  preso da `live()`, annidamento stesso-thread fuso, coda di render per
  mount con flush all'uscita esterna, decoratore `@live`); **vietato senza
  Application** (anche per i test si passa dall'App).

### Assorbito / chiuso

- Il ripiego v0.4 "tag custom JS dichiarati per nome / manifest widget" è
  assorbito da `CMP` (blocco con logica client = component con body JS;
  tag nativo opaco = `@element` in mixin).
- Pensionato `contrib/live` (ws_live è la live app).

---

## v0.7.0 + addendum renderer (2026-06-03, non ancora bumpato)

Modifiche al modello di rendering già nel codice, raccolte in
`roadmap/contract-addendum-renderer.md` (status 🟡), da consolidare nel bump
v0.8.0 insieme a sub-builder, eliminazione `render_old` e parte XSD. In sintesi:
`finalize` fuso (niente più dispatch `finalize_<shape>`); `XmlRenderer` è un
render vero (walk universale, pointer risolti, marker filtrati) e **non** un dump
`to_xml` — il raw resta `source.to_xml()` sulla bag; `_node_depth` sulla base via
`fullpath`. Le sezioni rendering/finalize di v0.7.0 sono state corrette in-place.

---

## v0.6.0 → v0.7.0 (2026-06-02)

Bump di **riconciliazione**: il contratto v0.6.0 descriveva un modello dei
data-element che il codice aveva già superato. Il v0.7.0 allinea il contratto
all'implementazione, senza cambiare codice (solo doc + docstring).

### Riconcettualizzato — data-element

- **Prima (v0.6.0)**: decoratore autonomo `@data_element` (modello
  `@subbuilder`, corpo ignorato), sui metodi `data` / `data_formula` /
  `data_controller`; kind dal **nome del metodo**; dispatch dedicato.
- **Dopo (v0.7.0, `DAT.3`)**: i tre data-element sono **`@element` ordinari**
  marcati `_meta={"data_element": True}` su `BagBuilderBase`, iniettati in ogni
  dialetto via `__init_subclass__` (dopo i tag del dialetto → override di
  omonimi). I nomi sono `data_setter` / `data_formula` / `data_controller`;
  il **kind è il `node.node_tag`**; il marker runtime è `_is_data_element`,
  settato in `element_call`; il dispatch passa per lo stesso `_command_on_node`
  degli element normali (niente più `_attach_data_element`/`_data_element_meta`).
  Il `value` del `data_setter` è un **attributo piatto** (non `node.value`),
  per non catturare il backref di una Bag dell'utente.

### Aggiunto — compute dei data-element (`DAT.4`)

Nuova decisione, assente dal v0.6.0. Esecutore unico `compute_logic(nodes)`
con due entry point (primo calcolo via `source.query` in `create()`; cascata
via `_nodes_to_compute`); `_compute_node` `match node_tag` sui tre kind;
`_bindings` via `runtime_values`; `data_logic` (property lazy, default
`[self]`) + `_resolve_logic_func` (func = `@staticmethod` per nome, sx→dx
prima-vince); `data_formula` pura, `data_controller` con `node`; macro
reattive `SET`/`GET`/`PUT`/`FIRE`. **Fetta 1** (una ondata) implementata;
**fetta 2** (cascata FIFO multi-ondata, anti-loop, ContextVar) rinviata.

### Promosso a implementato — reattività push Livello 0 (`RX.1`)

- **Prima (v0.6.0)**: `RX.1` dichiarava la reattività push "ammessa, non
  implementata".
- **Dopo (v0.7.0)**: il **Livello 0** (`handler.live(target)` context manager,
  re-render totale verso target su ogni mutazione, `RLock`, hook
  `on_live_enter`/`on_live_exit`, flag `_live_enabled`) è **implementato**.
  Restano rinviati la cascata fetta 2 (`DAT.4`) e i livelli con granularità
  SRC/DATA (`RX.4`).

### Corretto

- **`HND.4`**: `create()` non è più "setup() → main()" ma i **sei passi**
  reali (setup → main → register_pointer → primo calcolo → subscribe →
  `_live_enabled`).
- **Glossario / `BLD.1`**: rimosso il riferimento a `@data_element` dalla voce
  *Builder*; aggiunta la voce *data-element* nella forma corretta.
- **`DAT.2`**: tolto lo status interno "🔴 da progettare" (i pointer e la
  `pointer_map` sono implementati, mapkeep automatico incluso).
- **Documento pulito**: rimosso il blocco "Cosa cambia da vX" dall'intestazione
  del contratto (il delta vive qui); rimosso lo stato-codice inchiodato a
  hash/conteggio test (invecchia a ogni commit), sostituito da uno stato
  qualitativo.

### Invariato

`BLD.2`/`BLD.3`, `HND.1`/`HND.2`/`HND.3`/`HND.5`, tutta l'area `BAG`
(`BAG.4` cita `_command_on_node` — verificato corretto), `DAT.1`,
`RX.2`/`RX.4`, `SUITE`.
