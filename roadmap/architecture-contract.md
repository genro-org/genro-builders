# Architecture contract — genro-builders — v0.9.0

**Status**: 🟢 IN VIGORE dal 2026-07-26.
**Sostituisce**: v0.8.0 (archiviata in
`roadmap/outdated_versions/architecture-contract-v0.8.0.md`).

Il diff logico tra versioni del contratto vive in
`roadmap/CONTRACT_CHANGELOG.md`.

**Svolta della v0.9.0 — static first.** Il core è **statico**: un builder
che possiede il suo datastore piatto (l'handler è uscito il 2026-07-27,
area `HND` ritirata). La reattività fine non si ripara in
Python: si rifonda in un **motore separato** (`RX.5`, ricerca) — perché
l'apparato precedente (identità derivata, `target_id`, motore di regole,
corsia lazy, protocollo di patch) non era
reattività mal collocata: era il **surrogato di una struttura che non
esisteva**, che ricostruiva a posteriori l'identità che un albero
materializzato avrebbe avuto gratis. Multibuilder e segmentazione del
datastore escono con esso: erano la stessa feature del segmento `_`, e un
segmento condiviso non significa nulla senza più builder con cui
condividerlo.

**Stato del codice rispetto al contratto**: il codice è allineato su:
identità dei nodi, render subsystem (walk universale, dispatch per-nodo,
render in due passi), data binding pull-based, data-element e compute
"fetta 1", **datastore statico piatto sul builder** (un builder, un
datastore senza segmenti), **component** (`CMP`:
singolo/store/iterate/frattale). Il re-render è il modello di
aggiornamento: si mutano i dati e si rende di nuovo. Restano da
implementare: il **motore reattivo** (`RX.5`, ricerca) e con esso ogni
reattività fine; **`@container`** (`CMP.9`, deciso 2026-06-11),
`<domain>requires`/`include_components` (`CMP.6`) e lo **`@slot`**
(`PAG.6`, design completo, codice assente). Lo strato applicativo non è
più un'area di questo contratto: vive in genro-ws-web (`APP` ritirata).

---

# PARTE I — PREMESSA

## Scopo

Questo documento fissa i contratti architettonici di `genro-builders`.
È il **punto di arrivo** verso cui il codice converge, non la fotografia
istante-per-istante dello stato (quella vive negli handoff e in git).

Le decisioni sono organizzate per **aree tematiche**, identificate da un
codice `<AREA>.<n>`. Una rinegoziazione si fa esplicitamente: si bump-a
la minor del contratto, si conserva la versione superata in
`roadmap/outdated_versions/` e si registra il delta in
`roadmap/CONTRACT_CHANGELOG.md`.

## Glossario

- **Builder**: la grammar di un dialetto (`HtmlBuilder`, `SvgBuilder`,
  `CssBuilder`, `XsdBuilder`, ...) E l'identità di un documento: porta
  `name` (etichetta, non indirizzo), `source`, `create()`/`render()`.
  Una **pagina** è una subclass di builder con `main(self, root)`.
- **Source**: il bag (`SourceBag`) popolato in `create`, serializzato in
  `render`. Vive sotto il segmento strutturale `SOURCE_ROOT` (`_root_`).
- **Data**: il datastore, UNA Bag piatta posseduta dal builder:
  `builder.data`, raggiungibile da qualunque nodo come `node.data`
  (`HND`). Vive sotto il segmento strutturale `DATA_ROOT` (`_root_`) del
  wrapper privato `_dataroot`, come la source.
- **Data-element**: `@element` marcato `_meta['data_element']` che porta
  logica sui dati (kind: `data_setter`/`data_formula`/`data_controller`),
  trasparente al render, eseguito dal compute (`DAT.3`/`DAT.4`).
- **Component**: elemento di grammatica **nominato con body** (`CMP`):
  il nodo resta nominato nella source, l'espansione è un fatto effimero
  del render. Autosufficiente e guidato dai dati.
- **Container**: pezzo riusabile che **genera source alla chiamata**
  (`CMP.9`): il body corre una volta e scrive nodi veri, riempibili dal
  chiamante. Erede di `@struct_method` (nome pensionato).
- **Pointer**: riferimento a un dato (`^path` dichiarato come "segue il
  dato", `=path` passivo), risolto a render time leggendo la data bag.
  In statico i due si risolvono identici: `^` è una dichiarazione
  d'intento su cui agirebbe un motore reattivo.
- **Resolver** (pull): nodo con computazione lazy, eseguita alla lettura.
- **node_id**: identità opzionale e immutabile di un nodo, come una
  primary key; unicità **per documento**, garantita dal root builder
  (`BAG.4`).

## I due scenari d'uso

1. **Senza dati** — `name` omissibile (default: la tipologia del
   dialetto). Costruisce e rende, nessun pointer. Script, generazione
   statica.
2. **Con dati** — `setup(data)` semina il datastore, i pointer `^`/`=`
   si risolvono al render, i data-element calcolano al `create()`.
   Pull-only: nessun auto-render. L'aggiornamento è il **re-render**
   (`RX.1`) — si mutano i dati e si rende di nuovo, senza sezione critica.

I due scenari differiscono per quello che l'autore scrive, non per gli
oggetti in gioco: in entrambi c'è un builder e basta.

Il dettaglio della reattività vive in `roadmap/reactivity/`, **da
rileggere alla luce di `RX.5`**; il codice reattivo rimosso e dove
ripescarlo è in `roadmap/reactivity/removed-machinery.md`.

## Principio cross-runtime: un linguaggio, due interpreti

**Mai runtime misto.** O tutto Python (ricetta + render), o ricetta
Python + tutto il resto in JS (bag/builder JS sul client). Conseguenze:

- la macchina reattiva Python è dimensionata sul solo binario
  all-Python;
- la source è il **contratto semantico** fra gli interpreti: stessa
  ricetta + stesse mutazioni → stesso albero (golden test cross-runtime,
  da costruire);
- i component restano **nominati** nella source: ogni interprete ha la
  propria implementazione del body per quel nome (`CMP.1`).

**Identità per seriale (`target_id`).** Il server è autoritativo;
l'identità di un elemento nel target renderizzato è un **seriale per
documento** (`n1`, `n2`, ...) assegnato al nodo generante alla prima
emissione e conservato sull'oggetto (slot, mai un attributo della bag):
legato all'oggetto e non alla posizione, nessuna mutazione strutturale
lo invalida; deterministico (ordine di render) per i fixture
committati. Lo emette il render che lo chiede (`include_datapath`) su
OGNI elemento; l'id d'autore vince e rinuncia all'indirizzabilità. Il
render statico puro non porta identità: non gli serve.

L'**identità derivata** delle espansioni (`<base>.<label>....<ordinale>`)
esce con la v0.9.0: era la ricostruzione a posteriori di un indirizzo per
nodi che non esistono (`CMP.7`). Nel motore reattivo (`RX.5`) al suo posto
c'è un **path**, che ogni nodo di una bag ha per costruzione — ed è la
ragione per cui `id` esce dal core in modo strutturale e non come effetto
collaterale.
[Emendamento 2026-06-11: sostituisce "identità per path" — il path
slittava ad ogni insert, il seriale è inerte.]
[Emendamento 2026-07-26 (v0.9.0): il seriale resta come identità
d'elemento su richiesta; cade l'identità derivata delle espansioni e con
essa la mappa dei figli virtuali.]

---

# PARTE II — AREE E DECISIONI CHIAVE

## Area BLD — Builder (grammar)

### BLD.1 — Builder come subclass; grammatica estesa via mixin

Ogni builder è una subclass del builder base e definisce il proprio
dialetto (tag, `sub_tags`, `parent_tags`, regole di render). Il
pacchetto fornisce mixin opzionali per estendere la grammatica; il
dialetto base resta sempre nel builder. La grammatica si può arricchire
anche **per istanza** a runtime con i component di un mixin
(`include_components`, `CMP.6`): la schema di classe resta intatta.

### BLD.2 — Sub-builder: elemento marcato `_meta['subbuilder']`

Lo switch di dialetto a metà albero è dichiarato su un normale
`@element` con il marker `_meta['subbuilder']`. Da `<svg>` in giù il
builder attivo è `SvgBuilder`; cambia solo lo slot `_builder` dei nodi
del sottoalbero (`BAG.3`). Il marker ha **due forme**, entrambe
stringhe:

- **Nome di registro** (senza `:`): il nome canonico di un dialetto
  registrato (`"svg"`, `"html"`).
- **Riferimento di parametro** (`kwarg:attr`): la grammatica arriva dal
  call-site. `@element(_meta={"subbuilder": "app:grammar"})` su
  `application(code=, app=)` legge: *il valore che la ricetta passa
  come `app` porta in `grammar` la classe-grammatica del sottoalbero*.
  Una dichiarazione nel dialetto host, la derivazione alla riga della
  ricetta. La classe referenziata è un **mixin di grammatica** (stile
  `Html5Elements`), non un builder: il core fabbrica la classe builder
  (`(grammar, BuilderBase)`) una volta per classe-grammatica e la
  memoizza; la composizione/specializzazione di grammatiche è normale
  ereditarietà Python (decide l'MRO). Una classe referenziata che è
  GIÀ una sottoclasse di `BuilderBase` è usata as-is, senza
  fabbricazione. Kwarg assente → **nessuno switch**: il nodo resta nel
  dialetto host e, da nodo marcato subbuilder, è trasparente alla
  containment — non fa polizia sui figli: un tag ignoto al dialetto
  host solleva, un figlio del dialetto host è accettato. Errori —
  attributo dichiarato mancante, attributo non-classe, classe senza
  elementi (guard che si applica solo al percorso di fabbricazione) —
  rumorosi alla riga della ricetta. Il documento di grammatica esporta
  il riferimento verbatim, **senza promessa di ricostruzione** per il
  consumer (GRAMMAR_FORMAT §4, nota v1.x).

- **Propagazione del datastore**: `get_subbuilder` istanzia il
  sub-builder e gli propaga il DATASTORE del padre (a cascata sui
  sub-builder annidati, risincronizzato a ogni hit), così i pointer del
  sottoalbero risolvono sugli stessi dati del documento. Propaga la Bag
  contenuto (`data`) e il wrapper (`_dataroot`): un subscriber sul
  wrapper del padre riceve le scritture fatte dal sottoalbero. Il
  sub-builder è solo grammatica: non porta dati propri.
- **Confine letterale**: il nodo-involucro di confine fra dialetti
  (`svg` dentro html, `foreignObject` dentro svg) emette i propri
  attributi **letterali nei due sensi**: non appartiene per intero a
  nessuno dei due dialetti, quindi nessuna trasformazione
  dialetto-specifica vi si applica. Il tag dell'involucro appartiene al
  dialetto host: la grammatica montata non deve dichiararlo, e non
  impone nulla ai suoi figli attraverso di esso.

### BLD.3 — Builder = grammar; renderer come property `renderer_<mode>`

I renderer di un dialetto sono **property `renderer_<mode>`** sulla
classe builder; ogni accesso restituisce un'istanza fresca ed effimera
(vive lo spazio di una `render()`). La base dichiara `renderer_xml` e
`renderer_yaml` (ereditati da ogni dialetto); i concreti aggiungono i
propri (`renderer_html`, `renderer_svg`, `renderer_css`). Alias = una
riga di classe (`renderer_xhtml = renderer_html`). Niente registry: i
mode si scoprono per introspezione dei nomi `renderer_*`; mode
inesistente → errore esplicito.

`render(mode="xml")` è un render vero (pointer risolti, marker
filtrati); la vista grezza della source è `source.to_xml()` — non è un
render mode.

### BLD.4 — Grammatica severa a definizione di classe

Un item di `sub_tags` non riconosciuto dallo schema solleva
`ValueError` **alla definizione della classe** (validazione eager in
`__init_subclass__`, messaggio `Classe.elemento:`). Gli errori di
grammatica sono errori dell'autore del dialetto: emergono subito, non
alla prima chiamata.

---

## Area PAG — Il builder come documento/pagina

### PAG.1 — Il nome appartiene al builder

`BuilderBase(name=...)`: `name` è l'identità del builder — un'etichetta,
non un indirizzo (il datastore è piatto, `HND`). Omesso, default =
tipologia del dialetto (`_name`, es. `"html"`). Una pagina = una
subclass di builder con `main(self, root)`.

### PAG.2 — Source sotto `SOURCE_ROOT` (`_root_`)

La source vive sotto il segmento strutturale `SOURCE_ROOT = "_root_"`
di un wrapper-root: garanzia albero-non-foresta. È una **costante
strutturale, MAI un indirizzo**: la partizione semantica del documento
la decide l'autore col `datapath`, non una segmentazione imposta.
`self.source` è il payload che `main` popola; il wrapper ha il
backref acceso (necessario ad `abs_datapath` e a ogni risalita
ancestor).

### PAG.3 — Lifecycle: `create()` = setup + main + primo calcolo

```python
page = CustomerPage(name="customer")
page.create()                    # setup + main + calcolo dei data-element
page.render(target="out.html")
```

`create()` esegue: `setup(self.data)` (semina i dati), `main(self.source)`
(costruisce il documento), poi il **calcolo** di ogni data-element, una
volta, in ordine di documento (via `compute_logic`). Nient'altro: non
arma subscribe, non registra nulla.

Un builder senza dati fa lo stesso: data bag vuota, `setup` innocuo.

### PAG.4 — `render(mode, target, **opts)` sul builder, due passi

Il render appartiene al builder. `mode` default =
`_default_render_mode` del dialetto; `target`: `False` → ritorna la
stringa ignorando i target registrati; falsy → target registrato
(`set_render_target`); truthy → usato direttamente.

**Un gesto, due passi.** `materialize(mode, **opts)` cammina la source e
conserva il risultato in `materialized[mode]` (dict sul builder,
indicizzato per modo, simmetrico a `_default_targets[mode]`); `finalize`
consegna. `render` li compone, e resta l'API di ogni esempio e di ogni
test. Conservare il risultato è la base del render parziale (`RX.5`): una
struttura materializzata sopravvive alla chiamata e può essere
confrontata con la precedente. Un re-render sostituisce la voce.

**Il render non valida.** `materialize` cammina e produce, `finalize`
consegna: nessuno dei due verifica la grammatica. Un metodo che
renderizza *e* valida farebbe pagare a ogni nodo di ogni render un
controllo che l'autore non ha chiesto.

Non esiste un ingresso di render parziale: aggiornare = rendere di nuovo
(`RX.1`). Il render parziale su struttura materializzata è competenza
del motore reattivo (`RX.5`).

### PAG.5 — `node_by_id` sul builder; l'unicità la garantisce il root builder

Il lookup `node_by_id` vive **sul builder di pagina** e attraversa i
confini di dialetto (cammina la source vera del documento, sottoalberi
sub-builder inclusi). L'unicità di `node_id` ha lo stesso perimetro: **un
namespace per documento, garantito dal root builder** — il check alla
creazione interroga il root builder dell'albero di destinazione,
qualunque dialetto o punto d'ingresso crei il nodo. La stessa pagina
montata due volte non collide con se stessa su handler diversi. Lookup
walk-based senza indice mantenuto (`BAG.5`); il riferimento simbolico
`^#<id>.path` risolve nello stesso perimetro.

I sub-builder non hanno un namespace proprio: sono grammatica, non
identità — un'istanza per ospite per dialetto, **cached** sul builder
ospite (stesso pattern della cache dei renderer, `RND.1`), così ogni
sottoalbero `<svg>` del documento condivide lo stesso `SvgBuilder` e la
cache dei renderer (chiave `id(builder)`) li serve con un solo
sub-renderer.

### PAG.6 — `@slot(node_id)`: riempimento per id alla nascita (da implementare)

Complementare di `main`: un metodo della **pagina** (builder) decorato
`@slot("<node_id>")` viene invocato dal framework nell'istante in cui,
durante la costruzione, nasce un nodo con quel `node_id` esplicito — il
nodo è la radice su cui il metodo costruisce. Match esatto e letterale
(l'id è documentato da chi crea la struttura: "la grammar è
documentazione"); ordine indotto dalla costruzione (chi crea il nodo fa
scattare il riempitivo); composizione ricorsiva (uno slot crea nodi-id
che fanno scattare altri slot); le label auto-generate non scattano mai.

Caso guida: la **cornice** di una live app (`contrib/ws_live`) dichiara
i suoi punti di riempimento con id documentati (`ws-header`, `ws-left`,
`ws-footer`, ...); la pagina si abbona solo a quelli che le servono —
con un solo punto basta l'override di `main`, con N punti l'override
unico non scala. Inversione del controllo speculare al component
(`CMP`): il component è una struttura riusabile che l'autore piazza;
lo slot riempie un punto di una struttura creata da altri.

Spec di dettaglio: `roadmap/slot-decorator.md` (da riallineare: scritta
quando i metodi vivevano sull'handler; oggi vivono sulla pagina).
Decisioni implementative (punto di aggancio dell'hook, raccolta dei
metodi, comportamento dello slot orfano) in fase TDD.

### PAG.7 — `validate_source()`: i minimi di cardinalità si chiedono

Il massimo di cardinalità è verificato all'inserimento; il **minimo** ha
senso solo quando l'autore dichiara finito il documento — e lo dichiara
chiamando `validate_source()`, non renderizzando. Ritorna
`(fullpath, [tag mancanti])` per ogni nodo incompleto, lista vuota se il
documento è completo: **riporta, non solleva** — che farne è del
chiamante.

Ricalcolo fresco a ogni chiamata, NESSUNO stato memorizzato (la rimozione
di un figlio renderebbe stantio qualunque flag). Ogni nodo è verificato
contro la grammatica del **proprio** builder, quindi un sottoalbero
sub-builder è validato dal dialetto che l'ha scritto; i nodi che la
grammatica di contenimento ignora sono esclusi da
`require_sub_tag_validation` (data-element, involucri sub-builder,
component). Per i dialetti XSD è la prima rete strutturale, non
sostituisce la validazione XSD a valle.

Cammina la **source**: un component è il singolo nodo che l'autore ha
scritto, la sua espansione è un fatto del render e qui non si vede. La
domanda sul risultato effettivo — espansioni comprese — è
`validate_materialized(mode)`, che arriva col modo di render che emette
dati (`RX.5`): su una lista di chunk di testo non c'è nulla da validare.

---

## Area HND — RITIRATA: il datastore è del builder

`BuilderHandler` **non esiste più** (rimosso il 2026-07-27). Un builder
che legge pointer non ha bisogno di una sorgente dati separata: la
sorgente è sua.

Perché è uscito: metà dell'handler era `pointer_map` più i metodi che la
mantenevano — inerti senza Application, e senza consumatore, perché il
consumatore è il motore reattivo che non è mai arrivato. L'altra metà era
una Bag e un hook `setup`, cose che il builder ha già. Restava un oggetto
da costruire e legare per ottenere una Bag, e un `add_builder` il cui nome
mentiva sulla cardinalità (un solo builder, errore al secondo).

Quel che resta, e sta sul builder (`BLD`):

- **`builder.data`** è IL datastore: UNA Bag piatta per documento, backref
  acceso alla nascita. Un path assoluto non porta segmento iniziale
  (`counter`, non `page.counter`); non c'è segmento per builder né il
  segmento comune `_`.
- **Radice stabile** (issue #37, decisione 2026-09-29): `builder.data` è
  il valore del nodo contenuto `DATA_ROOT = "_root_"` di un wrapper
  privato `_dataroot`, backref acceso. Stessa forma della source
  (`PAG.2`), stessa ragione: il datastore è un albero, non una foresta.
  `DATA_ROOT` è una costante distinta da `SOURCE_ROOT`, con lo stesso
  valore. È una **costante strutturale, MAI un indirizzo**: i path
  d'autore sono relativi a `builder.data` e non la contengono.
  - Il nodo contenuto non si sostituisce mai per tutta la vita del
    builder; non esiste un gesto pubblico di sostituzione.
  - Il builder non espone API di subscription. Chi porta il datastore
    fuori dal builder (per esempio un runtime browser) si iscrive sul
    wrapper. Il subscriber riceve inserimenti, update e delete a
    qualsiasi profondità, con `pathlist` che comincia con `_root_`:
    `set_item("a.b", 1)` → `ins ["_root_"]` (autocreazione di `a`) poi
    `ins ["_root_", "a"]`; update → `upd_value ["_root_", "a", "b"]`;
    delete di `a.b` → `del ["_root_", "a"]`.
  - Stessa struttura e stessi nomi in genro-builders-js
    (genropy/genro-builders-js#11).
- **`node.data`** raggiunge la stessa Bag da qualunque nodo, risalendo al
  builder: stesso nome a ogni livello. Funziona anche su un albero
  staccato (un'espansione di component), che il vecchio `node.handler` non
  poteva — là era `None`, e `data_handler` faceva due tentativi per
  aggirarlo.
- **`setup(data)`** sul builder è l'unico override-point per seminare il
  datastore, chiamato da `create()` (`PAG.3`).
- **`get_subbuilder`** propaga il DATASTORE al sub-builder, dove prima
  propagava l'handler: stesso invariante, l'oggetto giusto.

Non c'è avviamento: `create()` costruisce, `render()` si chiama quando
serve, e l'aggiornamento è il **re-render** (`RX.1`).

**Thread safety non promessa**: proprietà ereditata da `genro_bag.Bag`.
Il framework non introduce lock sui mutatori né su `render()`.

Il codice rimosso, e dove ripescarlo quando la reattività sarà
disegnata: `roadmap/reactivity/removed-machinery.md`.

---

## Area APP — RITIRATA con l'handler

L'Application era lo strato fra il mondo esterno e l'handler, e la sua
presenza accendeva la tracciatura dei lettori. Uscita insieme
all'handler il 2026-07-27: senza `pointer_map` non accende nulla.

Il design del livello applicativo resta valido e vive altrove — in
**genro-ws-web** (l'implementazione è migrata col commit `6d3002a`), e il
disegno approvato in `roadmap/application-registry.md` (2026-06-10):
desktop a pane-iframe, registro delle pagine vive, websocket unico
master/satelliti con chiave di routing. Il motore reattivo (`RX.5`) dirà
di che strato ha bisogno; non lo anticipa questo contratto.

---

## Area BAG — Bag e nodi

### BAG.1 — SourceBag e SourceBagNode via mixin

`SourceBag` = `Bag` + mixin; `SourceBagNode` = `BagNode` + mixin. La
logica builder-aware vive nei mixin; le classi di `genro-bag` restano
intatte.

### BAG.2 — Layering

Base comune (dispatch grammar, metadati) + specializzazione semantica
della fase create/render. La data bag è `Bag` pura.

### BAG.3 — `_builder` slot; `data`/`root_builder` property via risalita

Il nodo porta il solo slot `_builder` (il builder attivo: il principale,
o il sub-builder nei sottoalberi `@subbuilder`). **Niente slot per il
datastore sui nodi**: `data` e `root_builder` sono property che risalgono
al builder proprietario — il datastore è unico per documento e vive sul
builder. `node.data` funziona anche su un albero STACCATO (l'espansione
di un component), perché il builder si risolve per catena ancestor e non
dalla radice dell'albero. Nodi leggeri: nessun dato duplicato, si risale
la catena ancestor.

### BAG.4 — `node_id` come primary key, unicità per documento

- **Unicità → controllo attivo** alla creazione da grammar (nel wrapper
  unico di creazione), nel perimetro del documento = root builder
  (`PAG.5`): con due id uguali `node_by_id` sarebbe ambiguo. Costo O(N)
  solo per i nodi che portano un `node_id`.
- **Immutabilità → nessun controllo**: mutare un `node_id` esistente è
  responsabilità del developer (walk stateless, nessuno stato derivato
  da proteggere).

### BAG.5 — Lookup walk-based, senza indice mantenuto

`node_by_id` è un lookup ad albero via `get_node_by_attr`; miss →
`KeyError`. Nessuna mappa cached: per source piccole/medie il costo è
invisibile; un'eventuale cache opt-in si introduce senza cambiare
l'API. L'assenza di indici rende sicuro by design l'hot-swap del
payload.

---

## Area DAT — Dati, pointer, data-element, presentazione

### DAT.1 — Resolver come capability del base

Un nodo può portare una computazione lazy (`BagResolver`), eseguita
alla lettura, sempre supportata (sync e async). Con dispatcher push
attivo i resolver possono diventare dependency-tracked.

### DAT.2 — Pointer risolti a render time; registrazione alla lettura

Un nodo della source può contenere un pointer; al render si legge dalla
data bag. Tassonomia completa: assoluti `^path`; relativi `^.x`/`^..x`;
simbolici `^#node_id.path` e scope `^#FORM.x` ecc.; con attributo
`^path?attr`. `^` sottoscrive, `=` legge una-tantum. La forma
`volume:field` è **uscita** in v0.9.0 con la segmentazione del datastore:
senza segmenti non c'è un volume da scegliere.

**La risoluzione vive sul builder** (`builder.runtime_values(node)`,
che legge il datastore via `self.data`); il nodo è il soggetto
(`abs_datapath` compone i path assoluti, `#parent` collassato — nessun
segmento anteposto). Il trigger è la **walk del render**: il walk
universale di `RendererBase` chiama `runtime_values` per ogni nodo; un
renderer speciale può guidare la propria walk.

**Lettura, non registrazione.** `runtime_values` **legge** il dato e
basta: `^` e `=` si risolvono identici, la differenza è la dichiarazione
d'intento dell'autore. La `pointer_map` (registrazione alla lettura,
`dict[abs_path, dict[id(node), node]]`) è uscita col resto del tracking
il 2026-07-27 — vedi `HND` e
`roadmap/reactivity/removed-machinery.md`. Il principio che l'aveva
generata resta buono e va ripreso dal motore reattivo: la mappa si
auto-popola come effetto della lettura, quindi **esiste solo dopo un
render**, e l'asimmetria è strutturale (aggiungere = effetto del render;
togliere = azione esplicita, perché il render non sa cosa esisteva
prima).

**Macro reattive sul nodo**: `SET` (scrive, reason default) / `PUT`
(scrive, `reason=False`) / `FIRE` (evento, `fired=True`, non persiste)
/ `GET` (legge) — alias maiuscoli di `set/get_relative_data`,
marcatura deliberata di un DSL reattivo.

### DAT.3 — Data-element come `@element` marcati

Un data-element porta logica sui dati invece di markup: `@element`
ordinario marcato `_meta={"data_element": True}`; kind dal `node_tag`
(`data_setter`/`data_formula`/`data_controller`); iniettati in ogni
dialetto da `__init_subclass__` (dopo gli element propri: un
data-element può overridare un tag omonimo); trasparenti al render;
positional mappati sui field della firma; il `value` del setter resta
attributo piatto (mai `node.value`), anche quando è una Bag.

### DAT.4 — Compute dei data-element

Esecutore unico `compute_logic(nodes)` **sul builder**. Calcolo in
`create()` (`PAG.3`): girano **tutti** i data-element, una volta, in
ordine di documento. `_compute_node` dispatcha sul kind: setter → seed;
formula **pura** `func(**bindings)` → scrive `destination`; controller →
`func(node, **bindings)` (effetti). I binding si risolvono sempre via
`runtime_values` (stesso risolutore di ogni reader). `func` =
`@staticmethod` risolta **per nome** via `data_logic` (sx→dx,
prima-vince, errori espliciti — forma canonica per il cross-runtime: la
source serializza il nome, non il callable).

**Calcola-poi-renderizza, una passata sola.** Non esiste flag per
chiedere l'esecuzione: tutti e tre i kind calcolano al `create()`, in
ordine di documento (la `query(deep=True)` percorre l'albero dall'alto in
basso). Quando `render()` parte il datastore è **completo**, quindi un
nodo può leggere un valore che un data-element scrive più in BASSO nel
documento. Corollario: `render()` resta **puro** — legge il datastore e
produce una stringa, non calcola nulla; due render dello stesso documento
danno lo stesso risultato.

È **una sola passata e non c'è ricalcolo**: una formula che legge un
valore scritto da una formula successiva vede il valore precedente, in
silenzio. Ordinare i calcoli è responsabilità dell'autore, esattamente
come in uno script — l'ordinamento per dipendenze è motore reattivo, non
statico. `data_logic` / `_build_data_logic` / `_resolve_logic_func`
restano intatti: sono la macchina che il motore reattivo (`RX.5`)
riprenderà.

[Emendamento 2026-07-27: prima di questa revisione formula e controller
calcolavano solo se marcati `_on_start=True`, e il renderer emetteva un
`UserWarning` su ognuno che incontrava in un documento non reattivo. Il
flag è stato **rimosso** (oggi è un attributo non dichiarato, quindi un
errore) e il warning con esso: si accendeva su tutti e 3 i punti della
suite, tutti falsi positivi — pagine corrette che avevano già calcolato.]

La cascata — raccolta per granularità contro la `pointer_map`, coda FIFO
breadth-first, anti-loop, ondate multiple — appartiene al motore reattivo
e non vive più in Python: la vecchia "fetta 2" non è rinviata, è
**ricollocata** (`RX.5`).

### DAT.5 — Presentazione lato dati: `_wdg`

Sul **nodo dati** (non sulla ricetta):

- `_wdg` — dict di attributi-eccezione che **viaggiano col dato** e si
  depositano sul nodo lettore, **vincendo** sulla ricetta (l'eccezione
  batte il default statico). Solo letture di valore.

Solo presentazione: mai sui binding delle formule (vogliono il dato
crudo), mai sulle letture `?attr`, mai su valori Bag.

The builders never format a value (amendment 2026-12-13, issue #72).
The data is only the value; it can come from a database read. On the
Source node, `format`, `mask`, `locale`, `places` and `dtype` are plain
attributes. The consumer (for example Gramlot) reads them and formats
the value. A `mask` on the data node has no effect on the render.

### DAT.6 — Template inputs consumati

Un attributo referenziato da un template `${...}` **dello stesso nodo**
è un input del template: una volta espanso è stato consumato e non
viene emesso da nessun renderer. La regola è il **consumo**, non un
prefisso: il nome è libero, è l'uso — visibile nella ricetta — che lo
marca. Idioma canonico "dato calcolato + unità d'autore":
`div(w='^mywidth', width='${w}px')`. Un attributo che deve essere sia
emesso sia riusato passa anch'esso da template.

---

## Area CMP — Component e Container

Design dei component del 2026-06-10 (verbale:
`roadmap/component-design.md`, decisioni D1-D10; qui la forma
contrattuale; implementato salvo `CMP.6` e il per-riga di `CMP.7`).
Risolve l'asimmetria che fece rimuovere i component alla v0.4:
l'espansione non entra mai nella ricetta.

L'area ospita **due cittadini** (emendamento 2026-06-11), distinti dal
discriminante della **riempibilità**:

- **`@component`** — vive nel *render*: espansione effimera che rinasce
  coi dati. Autosufficiente: il chiamante lo parametrizza, non ci mette
  contenuto. (`CMP.1`-`CMP.8`)
- **`@container`** — vive nella *source*: il body corre UNA volta alla
  chiamata e genera nodi veri, che il chiamante riempie. (`CMP.9`)

### CMP.1 — Elemento di grammatica nominato, con body

`@component` in un mixin (es. `CommonComponents`) entra in grammatica
come un element. Chiamarlo istanzia un **nodo normale nella source, col
nome del component e i suoi attributi**: nessuna espansione a
call-time. Il nome nella source è il contratto cross-runtime: ogni
interprete (Python oggi, JS domani) ha la propria implementazione del
body per quel nome.

### CMP.2 — Espansione solo a render-time, effimera

Il walk incontra il nodo component → crea una **new_root con tag fisso
trasparente a perdere** (costante strutturale, scartata al render) → il
body costruisce TUTTO dentro di essa, radice vera inclusa (tag e
attributi della radice = competenza dell'autore del component).
**Albero, non foresta**: esattamente un figlio nella new_root,
violazione = errore esplicito. L'espansione si rende e si butta.

### CMP.3 — Tre forme di chiamata; `store` e `iterate` distinti

1. singolo a parametri: `pane.address_block(company='^.company', ...)`;
2. singolo a record: `pane.address_block(store='^sender')` — `store` è
   **l'ancora dati** del component (rinominato da `value` il
   2026-06-10: evita la collisione con `node_value` e con l'attributo
   HTML `value`);
3. multiplo: `pane.div().state_row(iterate='^.states')` — un'espansione
   per figlio della Bag.

`store` non itera MAI: la cardinalità la dichiara l'autore con
`iterate`. Il contenitore esterno dell'iterate è del chiamante
(grammatica ordinaria). `iterate`/`store` sono parole della macchina:
consumate, mai passate al body né emesse. `store` non si risolve a
valore: è un path — la macchina lo stampa come `datapath` sul wrapper
a perdere dell'espansione (oggetto SUO), e i pointer relativi del body
(`^.company`) vi si ancorano per la normale risalita. Due piani:
contesto-base sul wrapper (macchina), ancoraggio fine nel body (la
label nell'iterate, niente nel singolo). I `^` dell'espansione si
risolvono al render ma NON si registrano (`CMP.7`); in pointer_map
resta il nodo component col suo `store` — al cambio del record il
blocco si ri-rende.

### CMP.4 — Dispatch nel walk e firma del body

`render(node)`: runtime_values PRIMA del branch; poi element (come
oggi) / **component** (terza gamba) / subbuilder. Component con
`iterate` risolto a Bag → un giro per figlio passando **solo
`node.label`**; senza → un giro coi kwargs della chiamata che saturano
la firma. Firma: `def nome(self, root, node_label=None, **parametri)`
(`node_label` solo nei component iterabili; un singolo non lo
dichiara). Il body aggancia la radice al dato (`datapath` dalla label,
relativa all'ancora `store`/`iterate` sul wrapper) e dentro usa
pointer relativi.

**Pass-through dei kwargs-pointer** (emendamento 2026-06-11): un kwarg
il cui valore crudo è un **pointer reattivo** satura la firma come
**pointer assolutizzato**, non come valore risolto — ed essendo assoluto
è context-free da sé (non inizia con `.`, quindi sopravvive al rientro in
`abs_datapath` su un nodo d'espansione). L'indirizzo deve raggiungere il nodo finale che
il body costruisce: lì si risolve come un pointer scritto a mano ed
emette il gancio di write-back (`data-value-pointer`) — risolverlo
prima del body lo consumerebbe (input muto). I valori non-pointer e i
pointer passivi (`=`) restano risolti. Vincolo: il body costruisce
struttura coi kwargs-pointer, non computa sul valore — la logica sui
dati appartiene ai data-element.

### CMP.5 — Nessuna validazione

Né di posizionamento né sul tag emesso dal body. La grammatica registra
e dispaccia. L'unico vincolo è strutturale (CMP.2).

### CMP.6 — Arricchimento per istanza

`include_components(*mixins)` inietta i component di un mixin nella
copia per-istanza dello schema (la classe resta intatta). La famiglia
`<domain>requires` sulla pagina (`pyrequires` per i component Python,
js/css a seguire) è da ricostruire sul modello attuale (era
sull'handler pensionato).

### CMP.7 — L'espansione è effimera: corretta senza reattività, materializzata nel reattivo

I pointer interni alle espansioni **non entrano mai** nella
pointer_map. In mappa c'è solo il nodo component (i suoi pointer
dichiarati). Con `iterate` i nodi ripetuti **non esistono**: la source
tiene UN nodo component (la ricetta), gli N blocchi sono un fatto del
render, gettato dopo l'uso — i nodi reincarnano a ogni render.

**Senza reattività questo è corretto e basta.** Nulla deve raggiungere
l'espansione: i pointer si risolvono come lettura a tempo di
composizione, e il blocco si rifà quando si rifà il render (`RX.1`).
L'espansione effimera non è un compromesso, è la forma giusta di una
ricetta.

**Storia, e perché la v0.9.0 la riscrive.** La v0.8.0 costruiva sopra
questa clausola un apparato per dare identità fine a nodi che non ce
l'hanno: identità derivata (catena `base.label....ordinale`), mappa dei
figli virtuali per il write-back, patch per-riga e di cella, catalogo
campo→ordinale, coda delle formule con dedup, indice di purge del
writeback, corsia lazy, motore di regole a coordinate. Funzionava ed era
profilato (vedi sotto). Ma era il **surrogato di una struttura che non
esisteva**: ricostruiva a posteriori l'identità che un albero
materializzato avrebbe avuto gratis. Aprire il "gate D9" (registrare i
pointer interni) richiedeva o riferimenti a nodi morti nella
pointer_map, o innestare l'espansione nella source — cioè materializzare
come struttura ciò che il modello definisce come output di render.

La risposta non è dentro `iterate`: è una **struttura materializzata** (`RX.5`), dove
le righe esistono come entità indirizzabili con fullpath propri, senza
toccare la source. La domanda "i nodi dell'espansione esistono?" ha
risposta diversa sui due lati, e questa è la soluzione, non il problema.
Tutto l'apparato è depositato in `genro-ws-web@c88c6e6`
(`attic/partial-render/`); la sua specifica è
`roadmap/render-layer-html-ws.md`.

**Numeri da conservare** (misurati il 2026-06-12, baseline per chi
costruirà il grid data-widget e il motore reattivo): coda delle formule —
un grand total con binding `^rows` su broadcast di 1500 righe passava da
2,9s a 113ms eseguendo una volta per flush invece di N; purge
indicizzato — la ri-registrazione scandiva la wmap per ogni riga (15,8M
di `startswith` a 1500 righe, 36M su un broadcast a 3000), e l'indice a
segmenti ha reso il primo paint lineare puro (750/1500/3000 =
1,53/3,09/6,20s, ~2,1 ms/riga). Il costo residuo era la costante
lineare: il body riesegue per ogni riga attraverso la macchina
grammaticale (~1/3), risoluzione e composizione dei pointer (~1/3), e il
documento viaggia come HTML intero (3,7MB a 3000 righe — il client è
innocente: parse 56ms, layout 340ms). Direzioni nominate allora e ancora
valide: riempimento progressivo a chunk (percezione) e grid data-widget
JS che riceve la proiezione JSON invece dell'HTML (costo).

### CMP.8 — Componibilità frattale

Component dentro component (normali/iterate, anche auto-ricorsivi su
dati ad albero), senza limite: stesso dispatch del walk per le
espansioni, datapath che si compongono attraverso i livelli,
subscription solo sul component più esterno (correttezza minima =
ri-rendi il blocco esterno). Terminazione data-driven; eventuale
backstop a contatore da decidere all'implementazione.

Complemento di selezione (master-detail, datapath variabile
`datapath="^..."`): `roadmap/reactivity/variable-datapath.md`.

### CMP.9 — `@container`: il pezzo riusabile che genera source

Deciso il 2026-06-11. `@container` in un mixin entra in grammatica come
un element (stesso dispatch `__getattr__` di `@component`), ma il body
corre **una volta, alla chiamata**, e scrive **nodi sorgente veri**:
con `target_id`, patchabili uno a uno, riempibili dal chiamante. Il
body riceve il nodo su cui è invocato e ritorna l'handle che ritiene
utile (la zona center, un oggetto-zone, la radice generata).

Il **discriminante** fra i due cittadini è la riempibilità: *il
chiamante ci mette contenuto suo?* → `@container`; *è autosufficiente
e guidato dai dati?* → `@component`. La conseguenza meccanica è
l'identità: un contenitore che ospita pane (es. iframe nel desktop)
DEVE essere fatto di nodi veri — un'espansione effimera non ha
indirizzabilità interna e degraderebbe ogni cambiamento a replace del
blocco intero.

`@struct_method` è **pensionato come nome**: la sua meccanica (parità
utente col legacy gnrwebstruct: firma `def nome(self, pane, **kwargs)`,
strip del prefisso, dispatch su nodo e bag) vive sotto `@container`.
Nessun periodo di doppio nome: i chiamanti migrano con il rename.

---

## Area RND — Renderer

### RND.1 — Walk universale, dispatch per-nodo sul dialetto del nodo

`RendererBase` offre il walk condiviso: per ogni nodo risolve
`runtime_values` e produce il frammento via `rendered_item`. **Ogni
fase per-nodo gira sul renderer del dialetto del nodo** (il `_builder`
del nodo decide, anche a metà albero); la cache dei sub-renderer è per
builder. Il walk **non valida** (`PAG.7`) e non compone: accoda i
frammenti in una lista, qualunque cosa siano.
`finalize(result, target, **opts)` compone e consuma il target
(writeable/callable/path; `None` → ritorna) — è il secondo passo di
`PAG.4`, chiamabile su un risultato già materializzato. Gli `**opts`
raggiungono walk e finalize; quelli di documento (`doc_header`) li
dichiara il finalize del dialetto. I dialetti object-based
sovrascrivono la composizione.

### RND.2 — Note di dialetto HTML

- **Booleani nativi per presenza**: per gli attributi booleani HTML
  (`disabled`, `checked`, ...) `True` → attributo nudo, `False` →
  assente (così `disabled='^locked'` reattivo funziona); `data-*` e gli
  altri attributi restano literal (`"true"`/`"false"`).
- **Escape del valore `style`** al punto di immersione nel markup (non
  nella normalizzazione).
- **Unità CSS = responsabilità dell'autore**: il renderer è un
  serializzatore, non un validatore CSS — niente auto-`px`, niente
  controlli sui numerici.

### RND.3 — CssRenderer legge gli attributi crudi

Il CSS oggi non è reattivo: `CssRenderer` legge `node.attr` crudo
(niente pointer/keyword). Quando il CSS diventerà reattivo, passerà a
`runtime_values` come gli altri.

---

## Area RX — Reattività

### RX.1 — Il re-render è il modello di aggiornamento del core statico

Si mutano i dati, si rende di nuovo. Nessuna sezione critica, nessuna
coda di render, nessun protocollo di patch: il render è già la funzione
che porta i dati nel documento, e rifarlo è la via più corta e sempre
corretta per rifletterne il cambio.

Escono con la v0.9.0 la `live()` come sezione critica, il decoratore
`@live`, la coda per mount (`add_render_path`), `render_nodes`, la
corsia lazy e il catalogo delle regole di riga; e con essi l'identità
derivata, l'optimizer di netting e la busta `replace`/`insert`/`remove`.
Il `target_id` NON esce: il seriale resta come identità d'elemento su
richiesta (`include_datapath`, vedi «Identità per seriale») — esce il
protocollo di patch che lo consumava. Il materiale è depositato in
`genro-ws-web@c88c6e6` (`attic/partial-render/`) e la sua specifica di
ricostruzione resta `roadmap/render-layer-html-ws.md`.

### RX.2 — Il dispatcher push è capability del base

Non esclusivo di una sottoclasse async; la differenza sync/async è solo
lo scheduling dei callback (immediato nel writer thread vs schedulato
nel loop). Il `Bag` porta gli eventi nativi (`ins`/`upd`/`del` su un
path): sono il vocabolario su cui il motore reattivo (`RX.5`) si costruirà.

### RX.3 — RITIRATA: la `pointer_map` è uscita col tracking

Era "opt-in sull'Application": `_register_path` no-op senza, mappa
popolata alla lettura con. Uscita il 2026-07-27 insieme all'handler e
all'Application: una mappa senza consumatore è un costo senza incasso —
il consumatore era il motore reattivo, mai arrivato.

Il **principio** resta da riprendere (`DAT.2`): registrazione come
effetto della lettura, mappa che esiste solo dopo un render, asimmetria
fra aggiungere e togliere. Il codice: vedi
`roadmap/reactivity/removed-machinery.md`, che dice anche quale difetto
non ripetere (scansione lineare su mappa piatta di stringhe).

### RX.4 — Organizzazione di `roadmap/reactivity/`

SourceDispatcher (topology) e DataDispatcher (valori) restano macchine
distinte nei livelli con granularità. Specifiche di dettaglio:
`reactivity/contract.md`, `reactivity/data-elements.md`,
`reactivity/variable-datapath.md` (visione: datapath variabile,
master-detail, collection store). **Tutte da rileggere alla luce di
`RX.5`**: descrivono l'apparato Python uscito con la v0.9.0.

### RX.5 — La reattività fine è un motore separato (ricerca)

Senza reattività la source è una **ricetta** e il render è il piatto: i
pointer funzionano come lettura a tempo di composizione, e l'espansione
effimera di `iterate`/`@component` è corretta perché nulla deve
raggiungerla (`CMP.7`).

Con reattività serve un terzo oggetto fra ricetta e piatto: una
**struttura materializzata**, la forma espansa della source. Non il
piatto (la stringa HTML) ma la struttura che *tiene* i punti reattivi —
è lei il target, porta la mappa, reagisce alle mutazioni, e si collega
al mondo (nodi DOM, widget). Là l'espansione di `iterate` è **reale
senza toccare la source**: le righe esistono come entità indirizzabili,
con fullpath propri e pointer registrati. Il gate D9 non va aperto: la
domanda "i nodi dell'espansione esistono?" ha semplicemente risposta
diversa sui due lati, e va bene così.

Sul filo passano **mutazioni di bag** (`ins`/`upd`/`del` su un path), non
operazioni DOM: Python dice *cosa è cambiato nella struttura*, il client
decide *come diventa DOM*. È così che `id` esce dal core in modo
strutturale — una mutazione indirizza un **path**, che ogni nodo ha.

**Due motori, non uno che si estende.** Il reattivo NON è il motore
statico con un render mode in più: è un **ridisegno separato**, che può
avere la sua discesa dell'albero e la sua attualizzazione. La grammatica
resta UNA — è il vocabolario dell'autore, e una pagina deve poter passare
da un mondo all'altro. Ne segue che i **data-element divergono nel
regime**: lo statico li ESEGUE al `create()` (`DAT.4`: è l'unico che può,
non c'è browser dall'altra parte), il reattivo li **trasporta** — sono
widget, Python non li esegue.

**Stato: ricerca, non implementazione** — progettarla mentre si
implementa è come è nato l'apparato scartato. Le clausole di questo
contratto che ostacolassero il ridisegno **si cambiano**: portano in
vicoli ciechi, non sono vincoli storici.

Direzioni sul tavolo, nessuna decisa:

- l'**espansione materializzata nella source** come valore di un
  resolver del `Bag` (lazy, cachato, invalidabile): i pointer interni
  starebbero su nodi che esistono, quindi entrerebbero nella
  `pointer_map` per costruzione e il gate D9 si aprirebbe da sé. Prezzo:
  la source dopo un render non è più quella che l'autore ha scritto.
  Precedente legacy: `GnrDomSrc.remote` (parametri prefissati sul nodo,
  marcatore sui parametri che sono path, `lazy` e cache dichiarati
  dall'autore per nodo).
- un **compiler** come oggetto separato analogo al renderer, che genera
  oggetti invece di markup. Il walk attuale compone **dal basso** (i
  figli sono frammenti finiti quando `rendered_item` li riceve), mentre
  un albero di oggetti vivi ha bisogno della discesa **dall'alto** — il
  padre esiste e si registra prima dei figli. Serve anche a genro-sql:
  una macchina, due usi. Riferimento: `GnrStructObj` del legacy.
- se i pointer restino **simbolici** nella struttura materializzata e si
  attualizzino alla consegna (allora è un template che vive fra due
  attualizzazioni) oppure siano risolti nella materializzazione.

---

# PARTE III — DISCUSSIONI APERTE

Aperte:

- **Preset sì/no**: il pacchetto deve fornire pagine-preset pronte
  (`HtmlPage`-style) o l'utente parte sempre da `HtmlBuilder` +
  subclass? (Decide la riscrittura di README/docs.)
- **`<domain>requires`** sulla pagina (`pyrequires` per i component,
  js/css per il layer web) — da ricostruire sul modello attuale
  (`CMP.6`).
- **Component**: ancoraggio datapath nella forma `value=`; backstop
  della ricorsione frattale (`CMP.8`).
- **`format` v2**: maschere per dtype/locale col contratto di
  formattazione cross-runtime (il legacy ha già il vocabolario,
  `gnrformatter`).
- **from_grammar** Python loader (companion di `to_grammar`).

Chiuse (per memoria):

- **SUITE dissolta** nel multibuilder handler (v0.8.0), il multibuilder a
  sua volta dissolto nell'handler singolo (v0.9.0), e l'handler stesso
  uscito il 2026-07-27 (area `HND` ritirata): un builder, che possiede il
  suo datastore piatto.
- **Reattività fine ricollocata** sul motore reattivo (`RX.5`): non si
  ripara in Python, e l'apparato v0.8.0 era il surrogato di una
  struttura mancante (`CMP.7`).
- **Component reintrodotti** col design `CMP` (la rimozione v0.4 è
  superata: l'asimmetria Python/JS è sciolta dal nodo nominato +
  espansione effimera per interprete). Il ripiego v0.4 "tag custom JS
  dichiarati per nome / manifest dei widget" è **assorbito**: il blocco
  con logica client è un component con body JS (`CMP.1`), il tag nativo
  opaco è un normale `@element` in un mixin (`BLD.1`).
- **`@struct_method`** pensionato come nome (2026-06-11): la meccanica
  (zucchero, parità legacy) vive come **`@container`** (`CMP.9`);
  **`to_grammar`** export.
- **Unicità/immutabilità `node_id`** asimmetriche, per documento
  (root builder) (`BAG.4`/`PAG.5`).
- **Registrazione alla lettura** (niente walk a priori; invariante del
  primo render) (`DAT.2`).
- **Template inputs per consumo** (non per prefisso) (`DAT.6`).
- **Presentazione lato dati** con `_wdg`, l'eccezione batte il default;
  nessuna formattazione dei valori (`DAT.5`).
- **Render in due passi**: `materialize` cammina e conserva in
  `materialized[mode]`, `finalize` consegna; `render` li compone
  (`PAG.4`).
- **Minimi di cardinalità: si chiedono, non si subiscono** — ricalcolo
  fresco in `validate_source()`, mai stato memorizzato, mai implicati dal
  render (`PAG.7`).
- **Pensionamento `contrib/live`**: ws_live è la live app.
- **No difensivo**: condizioni impossibili → errore esplicito; niente
  fallback silenziosi; `getattr` difensivo solo su duck-typing di API
  pubblica e oggetti di librerie terze.

---

## Riferimenti

Bozza v0.8.0 prodotta il 2026-06-10 nella sessione Claude Code locale
`a47d7ab4-be22-42aa-b2e9-bb0e198e6b40`, a valle del refactor
multibuilder (2026-06-08/09), della sessione di audit e pulizia
(2026-06-09/10) e della digressione di design dei component
(2026-06-10). Versione precedente: v0.7.0 (2026-06-02, sessione
`fc44e7ee-ee56-4600-89f6-1bf5dcf2f5f3`).

Contesto:

- `roadmap/CONTRACT_CHANGELOG.md` — diff logico tra versioni.
- `roadmap/component-design.md` — verbale D1-D10
  dei component (confluito nell'area `CMP`).
- `roadmap/reactivity/` — specifiche di dettaglio della reattività.
- `src/genro_builders/builder/base.py`,
  `src/genro_builders/builder/source_bag.py`,
  `src/genro_builders/renderer/base.py` — implementazione di
  riferimento.
