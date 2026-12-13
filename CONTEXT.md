# Context del projecte

Actualitzat el 13 de desembre de 2026. Llegir abans de treballar.
Revalidar Git, Slurm i BD: els estats següents són una fotografia.
Les instruccions actuals de l’usuari prevalen. Actualitzar les seccions,
no acumular un diari cronològic.

## Pla de revisió del manuscrit

Objectiu: fer del cens estàtic i les interaccions el resultat principal del
118. Situar els contrastos EMT/Floquet i el benchmark dins del seu abast.

- [x] Reproduir el pipeline de zero i contrastar els recomptes amb el paper.
  IEEE9: 78 casos, 28 N−2 simulats. IEEE118: 28.680 casos, cens complet,
  296 parelles amb problemes malgrat que els dos N−1 passaven el criteri
  estàtic relatiu, i cap N−2 simulat a la passada de producció.
- [x] Ajustar resum, introducció i conclusions. El resum ja posa el cens
  al davant, explica el mode creixent del cas base i distingeix les etiquetes
  heretades de les simulacions. PDF recompilat en 8 pàgines.
- [x] Precisar el mètode. Equacions comprovades contra els CSV del 9 i del
  118. El manuscrit separa cobertura directa i heretada, explicita la
  precedència de la poda i els llindars de l'Arnoldi d'un mode.
- [x] Tancar els resultats. El text documenta l'agreujament al bus 38,
  compara els quatre exemples modals amb els N−1 i el base, i explica el
  cas 65_1 i la demanda separada màxima de 110 MW. El 9 aporta la prova
  funcional dels 28 N−2 executats. PDF recompilat en 8 pàgines.
- [x] Tancar el benchmark i la reproducció. Verificats a Slurm els sis
  jobs i el guany d'1,90× en temps de paret (1,96× en processament).
  El paper distingeix slots del runtime i CPU assignades, i el protocol
  identifica els models, opcions, versions, RAW i lot de 32 casos.
  El contrast a igual concurrència s’ha completat i validat.
- [x] Revisar text, taules i figures. PDF en format IEEE comprovat en
  8 pàgines, a punt per a revisió dels coautors.
- [x] Validar i incorporar l'auditoria modal dels 766 N−2 dins dels límits
  de tensió i amb fallada modal heretada. Tots presenten creixement verificat.
- [x] Validar els temps i diagnòstics dels jobs d'1 a 16 nodes i el
  contrast a igual concurrència.
- [x] Incorporar al manuscrit la comparació completa d’1 a 16 nodes,
  amb durada total en segons, hores i minuts entre parèntesis, i acceleració. Les proves de 32 casos,
  inclòs el contrast a igual concurrència, queden al protocol de reproducció.
### Revisió crítica independent

- [x] Delimitar el punt de treball del 118. Explicitar la configuració del PF,
  l'incompliment de base i l'abast dels rànquings i dels modes.
- [x] Completar el resultat estàtic. El manuscrit contrasta les 296 parelles
  que fallen malgrat dos N−1 que passen amb les 160 que passen malgrat un
  N−1 amb nova violació de tensió. Amb el mateix cens, els tres criteris
  de tensió donen 7.256, 16.699 i 27.675 N−2 amb problemes, i 12, 13 i 45
  components empatats al màxim. La segona revisió confirma que, entre les
  parelles amb dos N−1 que passen, fallen 296/21.321, 87/8.256 i 0/6,
  respectivament. El manuscrit en dona els denominadors i resumeix a les
  conclusions els líders per freqüència i pels MW separats en N−1 i N−2.
- [x] Delimitar l'auditoria modal. El manuscrit separa la producció de
  l'auditoria directa dels 766 casos que compleixen tots els límits de
  tensió (2,93% dels 26.106 N−2 amb fallada modal heretada). El creixement
  verificat es refereix a aquest subconjunt.
- [x] Precisar la verificació numèrica. El manuscrit distingeix el
  refinament sense projecció del càlcul amb tangent consistent, explica
  els controls numèrics i desglossa els 7 diagnòstics modals dels 28
  N−2 enviats al cas de 9 busos.
- [x] Tancar el benchmark del pipeline. El manuscrit separa temps de
  processament i total, documenta el cost en node-hores i delimita la cota
  temporal amb les durades mesurades al job de 16 nodes.
- [x] Verificar la reproducció. Repositoris públics, RAW verificat amb
  SHA-256 i revisió del submòdul, i protocol amb les comandes del
  benchmark complet i la selecció de l'auditoria modal. Per decisió de
  l'usuari, l'enllaç al repositori del projecte queda fora del manuscrit.
- [x] Enviar als coautors el PDF intern v2.0 de 9 pàgines. L'Alexandre
  confirma l'enviament el 13 de desembre de 2026.
- [ ] Recollir els comentaris dels coautors i preparar la versió d'enviament
  i el suplement de reproducció.

El transitori de 65_1 queda com a seguiment. Un estudi de risc operatiu o
d'encert de la poda modal requeriria una validació experimental específica.

## Objectiu i decisions vigents

Mantenir el format IEEE i escriure els títols del manuscrit amb majúscula
inicial, sigles i noms propis. La versió actual té nou pàgines
i es pot ampliar si cal espai per explicar el treball.
La còpia interna per als coautors porta la versió v2.0 (13 de desembre
de 2026) en una nota a la primera pàgina.

Objectiu del projecte: executar una xarxa compatible de qualsevol mida
passada com a fitxer i obtenir l'índex de risc i la cobertura per element.
La pregunta aplicada és quins elements donen problemes en més escenaris
quan cauen i quina conseqüència poden tenir en N−1 i N−2. L'índex compta
escenaris amb problemes i els resultats per cas en mostren les conseqüències.
Tots dos orienten la revisió d'elements. Una priorització de manteniment
també necessita la probabilitat de fallada i l'efecte del manteniment.
Al manuscrit, el cens es presenta com a «Exhaustive Static Contingency
Assessment» i després s’abreuja a «static assessment».
Al manuscrit i als seus SVG, els elements es mostren amb L-, G- o T-
seguit del codi del fitxer, que es conserva a les dades.
IEEE9 és la prova petita per depurar i validar. IEEE118 és el cas d'estudi
del paper conjunt power systems/HPC. Cap dels dos defineix la mida,
els noms dels busos o els IDs que admet el pipeline principal.

Acabar un sol manuscrit amb el 118: cobertura i poda del catàleg,
intervals de vulnerabilitat i comparació controlada entre nodes amb
el planificador natiu de PyCOMPSs. El solapament de fases N−1/N−2,
la planificació pròpia i l'extensió a N−3 o xarxes més grans queden
com a possibles treballs posteriors.

L'entrada genèrica és `--grid` i la sortida principal és
`<xarxa>_risk_index.csv`. Els altres fitxers de dades de l'informe són
`<xarxa>_scenarios.csv` i `<xarxa>_summary.json`.
La fase d'informes desa automàticament `risk_report.md` en anglès i
genera gràfics `risk_*.svg`. El pipeline no requereix TeX Live.
S'enumeren línies, generadors i transformadors de dos debanats. El catàleg
desa el nom i codi de la xarxa per element. Per a BD antigues, passar el
fitxer original a `risk_analysis.py --grid` per recuperar-los sense recalcular.
L'índex principal és la fracció de fallades entre els casos que
inclouen el tall de l'element, amb N−1 i N−2 separats i límits pels no
resolts. `--failure-rates` amb un CSV `type,index,failure_rate` afegeix
un resum N−2 ponderat sense alterar la fracció principal. Cada parella
rep el pes del company de tall, amb pes unitari si falta una entrada.
L'entorn s'instal·la amb `requirements.txt` des de l'arrel.
Validar xarxes més grans o diferents després de tancar el paper. El filtre
redueix simulacions cares, però encara s'enumeren les combinacions N−2.
Conservar els límits i la cobertura quan hi hagi casos no resolts.
Per decisió de l'usuari, el paper i els càlculs del 118 fan servir només
el RAW original `IEEE118busNREL.raw` de 50 Hz, sense canviar-ne el
despatx, el bus de referència, la freqüència o la resta de dades.
La freqüència de 50 Hz ja és a la primera incorporació del RAW
`IEEE118busNREL.raw` (`a8c1c9f`) i a la seva línia similar de fitxers REE
des del commit `2d064df`. No s'ha convertit durant aquest projecte.
L'arxiu de la Universitat de Washington documenta l'origen històric
del sistema IEEE118. Peña et al. (DOI 10.1109/TPWRS.2017.2695963)
descriu el NREL-118 publicat, però no està establerta l'equivalència
del nostre RAW amb aquell model. El manuscrit identifica el fitxer
exacte i la freqüència que consta a la capçalera.
Rossi et al., *Data generation for stability studies of power systems
with high penetration of inverter-based resources* (DOI
10.1016/j.ijepes.2026.111931, PII S014206152600373X) és l'antecedent del
grup sobre mostreig de punts de treball i control amb PyCOMPSs. El
manuscrit el cita com a treball relacionat. L'article i els fitxers
públics consultats no documenten la freqüència ni acrediten que hagin
utilitzat exactament el nostre RAW.

El cas base i tres contingències N−1 del 118 tenen referències numèriques.
El pilot multinode de 16 casos mostra una acceleració de 1,92× en passar
d'un node a dos. El benchmark final de 32 casos, amb tres repeticions
per configuració, dona 1,96× i 97,9% d'eficiència.

- Català, eficiència i autonomia; pocs fitxers i experiments justificats.
  Prioritzar casos per ID de les BD originals, sense còpies innecessàries.
- Només desactivar elements de contingència. No canviar slack, setpoints,
  R/X/G/B, taps, Vnom, connexions, ni inventar impedàncies de seqüència
  o afegir dispositius físics per fer convergir el model.
- PF observat no convergit i múltiples illes són risc. Excepcions sense
  PF mesurat i modes no resolts són desconegut, no inestabilitat demostrada.
- `--n2-conditioned` avalua i desa N−1 abans de seleccionar N−2. Si un
  tall simple falla, el doble tall que l'inclou es classifica com a fallada
  heretada, sense simular. Es conserva el motiu (illes, PF o modes) i l'ID
  original. Cada parella representa la configuració amb tots dos
  elements fora de servei. Les seqüències ordenades, amb estat intermedi
  i temps entre talls, queden fora de l'estudi. El paper explicita que
  una parella hereta la fallada encara que l'altre N−1 passi l'avaluació.
  Si hi ha un N−1 no resolt i no consta cap fallada que es pugui
  heretar, el doble tall és `n2_n1_unresolved`. La causa del N−1 s'investiga
  per separar les limitacions de VeraGrid i els problemes del sistema. Un cas amb
  illes es resol abans del PF, també quan s'executa directament per ID.
  Si el transitori EMT no supera el control numèric, es desa
  `emt_health_unresolved` i s'evita el càlcul modal.
- Preservar docs/, bug/, canvis VSCode de l’usuari i format IEEE del paper.
  stability_analysis és un altre estudi: només en fem servir el RAW.
- Actualitzar `paper/slides/` i el guió només quan l’usuari ho demani explícitament.
- VeraGrid_TenSyGrid ha de quedar com al remot: no restaurar pedaços ni fer
  fork. No push automàtic ni missatges externs. L’usuari vol revisar canvis.
- L’usuari permet sobreescriure resultats originals. En aquesta regeneració
  del9 volia esborrar personalment la BD: ja ho ha fet, verificat absent.
  No tornar a esborrar-la ni regenerar-la per reprendre un job interromput.
- Monitor eliminat i salloc49574709 cancel·lat. No recrear-los ni prometre
  avisos automàtics amb el xat tancat. Slurm sí continua independentment.

## BSC i següents passos

- Fer servir la partició de CPU GPP amb el compte `bsc15`. `gp_debug`
  és per a proves petites d'un node i fins a 120 min. Amb l'associació
  actual, el compte només té un job de debug en execució alhora.
  `gp_bsccs` és per a pipelines complets i proves multinode, amb un
  límit de 2880 min per job segons `bsc_queues`. Si una prova necessita
  GPU, parlar-ne amb l'usuari abans de reservar a ACC.
- Prefixos de nom Slurm: `d_` per a `gp_debug` i `g_` per a `gp_bsccs`,
  també en enviaments manuals. `pycompss_mn.sh` els posa automàticament.
- Els benchmarks actuals fixen `COMPSs/3.4.post2609` i `python/3.12.1`.
  El llançador carrega hdf5 i Python, neteja `PYTHONHOME` i `PYTHONPATH`,
  carrega COMPSs i activa `.venv`. Mestre i workers usen `local_disk`;
  la BD, els logs i els informes es desen al disc compartit.
- A GPP estàndard, BSC assigna 2 GB per CPU sol·licitada. El llançador
  demana CPU i deixa que Slurm assigni la memòria. El valor per defecte
  de `NATIVE_THREADS` és 1. `COMPUTING_UNITS` reserva slots per tasca:
  el valor per defecte és 1; les comparacions actuals del 118 en reserven 4.
- Fixar el límit amb `EXEC_TIME` al llançar COMPSs. El llançador prescindeix
  de `--wall_clock_limit`; ampliar només el límit de Slurm d'un job en marxa
  no amplia el límit intern de COMPSs.

1. IEEE 118: validar la comparació completa d'1, 2, 4, 8 i 16 nodes i el
   contrast a igual concurrència. Verificar informes, diagnòstics i
   recomptes abans d'incorporar els temps i les node-hores al manuscrit.
2. Manuscrit IEEE 118: recollir la revisió dels coautors i tancar la versió
   d'enviament. El 9 és una prova de validació del pipeline.
3. ACTIVSg2000: identificar l'expressió i el component que provoquen
   la divisió per zero. Comparar el tall amb el cas base. És un experiment
   independent del manuscrit IEEE 118.

## Git i mapa de codi

Repo principal a la branca `main`. Revalidar HEAD i els canvis locals en reprendre.
El submòdul de VeraGrid executa `11ce9bd95` (master = origin/master),
sense pedaços. Actualitzat el 7/12 després dels dos benchmarks. Els tres
CSV amb CRLF tenien els bytes idèntics a l'antic HEAD; s'ha aplicat el
fast-forward amb una excepció local i temporal a la conversió de text.
L’usuari demana revisar periòdicament el remot. En reprendre experiments,
fer `git -C VeraGrid_TenSyGrid fetch origin master` i revisar els commits.
Fer `git pull --ff-only` quan hagin acabat els jobs que utilitzen el checkout
compartit. MN5 denega `crontab` per a aquest compte i no hi ha revisió programada.
Els 14 commits nous inclouen una millora de la tangent EMT, que es calcula
després de la inicialització. Cap canvi directe al validador periòdic o a
l'assemblatge DAE que el crida.
Pedaços antics recuperables a stash@{0} de l’engine:
«Local EMT patches before user-requested upstream restore 2026-12-01».
Inclouen el validador PI, fix de definicions duplicades/tap² i tests.
Estan RETIRATS; resultats antics amb aquests pedaços no validen el remot.

- main.py + local_exec.sh/pycompss_mn.sh: pipeline i launchers principals.
- contingencies/contingency.py: física, models i classificació.
- contingencies/transformer_model.py: adaptador PI propi que conserva G/B
  i taps dels equivalents importats com a transformadors. Continua actiu
  FORA de VeraGrid. «Motor sense pedaços» no vol dir projecte sense adaptador.
- validation/base_case.py: captura completa, salut temporal, periodicitat,
  residus modals i operador dens del mateix problema si dimensió<=256.
- validation/run_base_case.sh: únic launcher de validació de cas base.
- validation/test_transformer_model.py: proves amb engine; tests/: lleugeres.
- validation/EMT_FIX_REVIEW.md: HISTORIAL de correccions retirades, no estat actual.

Prototips compactAD, perfils i launchers duplicats ja eliminats per petició.
No recuperar-los automàticament; queden evidències a outputs/validation/.

## Pipeline i BD

Producció: PF equilibrat explícit (pf_results_3ph=None), illes, salut EMT
20ms amb pas1us i després un altre problema EMT per Floquet/Arnoldi:
12modes,600passos/període, StructuralAD. Cap fallback PF3 ni seqüència inventada.
Upstream ha desactivat _validate_connections(); no reactivar el recompte.
El filtre propi de menys de2connexions també s’ha retirat: només diagnòstic.

BD originals:
- outputs/databases/results_IEEE_9_Bus.db: regenerada pel 49769380 amb
  78 contingències úniques (12N1+66N2). La BD anterior tenia 144 files.
  Consultar les definicions noves abans de reutilitzar IDs antics.
- outputs/databases/results_IEEE118busNREL.db:28680files (239N1+28441N2).
  Històricament totes isolated_buses per SARGENTS, que té una sola línia;
  això no prova illament físic (files amb1illa i PF convergit). Recalcular,
  no relabelar manualment. ID1 actual118=línia0, sense altres desconnexions.
- PK=contingency_id, taula contingency_results. Consultar en mode readonly.
- RAW118: stability_analysis/stability_analysis/data/raw/IEEE118busNREL.raw.

Sense selecció, main regenera i després calcula i genera informes de risc.
Una execució local completa inclou per defecte el cens directe i els rànquings
SVG. Es pot ometre amb `--skip-static-census`. Al BSC i en represes, es pot
afegir amb `--static-census-out DIR`.
--grid/--db seleccionen xarxa/BD; --reset-db força esborrat.
--ids, --pending, --all NO regeneren; --skip-risk omet informes.
config.py encara9 i CLEAR_DB_ON_START=True: no executar sense flags per
reprendre resultats. --batch-size256 és mida de transacció, no concurrència.
Només el mestre accedeix a SQLite; workers calculen.

La comanda completa del README fa preprocess, cribratge N−1 amb
`--pilot-dominant`, poda amb `--n2-conditioned` i informes de risc en un
sol job. Usa un directori nou per a la BD, els logs i la cau. El mode
dominant és optatiu i només s'aplica al N−1 del catàleg condicionat.
Un mode no creixent queda no resolt. Els N−2 elegibles segueixen
el càlcul modal estàndard. Represa amb `--pending` i la mateixa BD.
75 tests locals passats. Preprocess temporal del RAW118 verificat:
239 N−1, 28.441 N−2 i 239 elements. Prova completa IEEE9 a gp_debug,
job 49895718, a `outputs/validation/ieee9_full_dominant_nQuXtbpX/`.
Completat en 42m23s (sortida 0). BD i informes verificats amb 78
casos i 12 elements. N−1: 3 illes i 9 no resolts (8 ARPACK no
convergit i 1 rebuig de la inicialització periòdica). N−2: 30
hereten illes i 36 queden no resolts; zero simulacions N−2.
La prova confirma el flux complet de la comanda. El mode dominant
del paper ha funcionat al 118 i té cobertura limitada en aquest 9.
El primer intent 49895671 va fallar abans de crear la BD perquè
enqueue_compss va dividir el camí amb espais; la prova usa l'IEEE9 per
defecte. El camí RAW118 del README passa sense espais.

Reproducció completa del 118 amb una comanda: job 49919786 a gp_bsccs,
1 node, límit 12 h, 16 slots de worker, CU=4, un fil natiu i motor
11ce9bd95. BD, informes i logs independents a
`outputs/validation/ieee118_full_h22FYZPk/`. Cancel·lat per decisió de l'usuari abans d'arrencar. Es prioritza
el cens directe de criticitat N−1 i N−2 del job 49920686.

Reproducció integral des de zero demanada el 9/12. Dues BD noves i
informes a `outputs/validation/end_to_end_TGvb6IIs/{ieee9,ieee118}/`.
Tots a gp_bsccs, motor 11ce9bd95, 16 slots per node, CU=4, un fil natiu.
IEEE9: 49929528, 1 node i 8 h, modal estàndard i poda N−2.
IEEE118: 49929530, 2 nodes i 12 h, RAW original, pilot dominant N−1 i
poda N−2. Tots dos generen el resum de risc PDF, CSV, JSON i gràfics SVG.
Censos directes dependents de l'èxit dels pipelines: 49930057 (9)
i 49930058 (118).
Cadascun verifica la BD i els informes nous abans d'executar el cens
complet i generar el rànquing i la figura d'interaccions en SVG.
Els quatre jobs s'han cancel·lat a petició de l'usuari abans d'arrencar.
Slurm confirma `CANCELLED` i 0 s d'execució per a tots quatre.

Prova posterior des de zero amb `outputs/` absent i rutes per defecte:
`pycompss_mn.sh` va crear `outputs/logs/compss/`. IEEE9 a gp_debug
49930704, modal estàndard, 1 node i 120 min. Substitueix 49930699
cancel·lat abans de generar la BD per corregir la ruta relativa del cens.
El cens del 9 va dins de la carpeta estàndard de l'informe. El job
49930738 comprova els 78 casos i els fitxers dels informes i del cens.
IEEE118 49930739 a gp_bsccs (2 nodes, 12 h, pilot dominant i RAW original)
depèn de l'èxit de 49930738 i completa també el cens dins l'informe.
El 49930704 va fallar en la comprovació de pdfLaTeX al node abans de crear
la BD. El 49930738 es va cancel·lar automàticament i el 49930739 va quedar
amb la dependència fallida. Els informes nous són Markdown a petició de l'usuari.

Repetició amb Markdown verificada de principi a fi el 10/12. El 49930930
(IEEE9, gp_debug) va acabar en 5m27s. El verificador 49930931 va passar i
va desbloquejar el 49930932 (IEEE118, gp_bsccs, 2 nodes), acabat en 2h29m22s.
Tots tres amb sortida 0. Bases noves a `outputs/databases/` i informes
i censos a `outputs/plots/risk_analysis/results_IEEE_9_Bus/` i
`outputs/plots/risk_analysis/results_IEEE118busNREL/`. Verificats els
catàlegs (78 i 28.680 casos), Markdown, fitxers de dades i rànquings SVG.
El 9 va simular 28 N−2. Al 118 no hi havia N−2 elegibles per a EMT sota
la poda, però el cens directe va avaluar les 28.441 parelles. El tall
del generador 65_1 continua sent l'únic N−1 no resolt al 118.
El manuscrit hi afegeix els segons de processament del mestre i del cens
per separat: 252,38 i 2,59 s al 9, 6.399,87 i 2.317,88 s al 118.

Comparació completa del 118 des de zero amb 1, 2, 4, 8 i 16 nodes,
reenviada l'11/12 a gp_bsccs amb prefix g_ (jobs 50011110, 50011111,
50011113, 50011114 i 50011116, respectivament). Els cinc jobs originals
50001636–50001639 i 50001707 s'han cancel·lat abans d'arrencar.
Cada job crea el catàleg i la BD, executa N−1 amb mode dominant i
poda N−2, i genera informes, cens estàtic i rànquings. Al mateix lot
s'utilitza el RAW original, el mateix motor i el mòdul COMPSs
3.4.post2609. Configuració comuna: 16 slots de worker per node, CU=4,
un fil natiu, batch-size 1, límit 12 h, bases i memòries cau separades.
Manifest dels jobs i logs a
`outputs/validation/ieee118_e2e_XCSraRF4/jobs.tsv` i a les carpetes per node.
Pendent de contrastar temps de paret i node-hores de Slurm, temps de
processament, informes i cens, i la coincidència dels diagnòstics i
recomptes del catàleg complet. L'auditoria modal directa dels 766 N−2
és un experiment separat.

Contrast complementari a igual concurrència, enviat l'11/12 a gp_bsccs:
50011377 (1 node amb 32 slots) i 50011379 (2 nodes amb 16 slots per
node). Mateix lot verificat de 32 N−1 del benchmark, CU=4, vuit tasques
simultànies, un fil natiu, un mode dominant i memòria cau buida per job.
Una execució per configuració, sense informes ni cens. Manifest i IDs a
`outputs/validation/ieee118_equal_concurrency_rY4DvG5i/`. Pendent de
verificar el temps i l'acord dels 32 diagnòstics i exponents.

Resultats validats el 13/12. Els set jobs del 118 van completar-se amb
codi 0. Pipeline complet d’1, 2, 4, 8 i 16 nodes: 04:07:30, 02:26:39,
01:35:32, 01:10:47 i 00:56:29, respectivament. Processament del mestre:
12404,18; 6298,43; 3254,37; 1738,77 i 897,52 s. El cens dura 2294–2316 s.
Els cinc informes existeixen i coincideixen els 28680 diagnòstics del
cens i de la BD, cas per cas. Diferència modal màxima respecte d’1 node:
1,23·10⁻⁹ s⁻¹. Acceleració total 4,38× i de processament 13,82× a 16 nodes.
A igual concurrència, 1 i 2 nodes: 15:53 i 15:43 de temps de paret,
909,51 i 893,97 s de processament; 32 diagnòstics i modes coincidents.
Una execució per configuració en aquestes dues comparacions.

Al manuscrit, el límit inferior amb les durades del job de 16 nodes
(50011116) és 42,6 min: el cens en sèrie (2308,54 s), l'informe de risc
(6,04 s) i el N−1 més llarg (242,32 s, cas 29) són seqüencials. L'arrencada,
el catàleg, la criba N−2 i els gràfics afegeixen temps. El protocol de
rendiment recull les fonts.

Auditoria modal N−2 del 10/12 a
`outputs/validation/ieee118_n2_voltage_audit_BWEVElAV/`. Inclou els 766
casos connectats, amb flux convergit i dins dels límits de tensió que
havien heretat fallada modal. Pilot 49977702 a gp_debug, 24 casos, 1
node i 2 h. Els 742 casos restants es reparteixen en dos lots generals
49977703 i 49977704, cadascun de 371, 2 nodes i 12 h. Configuració
validada de 16 slots per node, CU=4, un fil natiu, 600 passos i un
mode Arnoldi amb control de residu i tancament. Sense alterar RAW,
motor o BD original. Les seleccions, amb llavor 42, són a
`selection.csv` i `selection.json`. Els quatre jobs van acabar amb codi 0.
El resum 49977731 va generar `audit_report.md`, `audit_cases.csv` i
`audit_summary.json`. Els 766 identificadors són únics i coincideixen amb
la selecció. Tots tenen creixement verificat (+26,52 a +33,37 s⁻¹),
residu relatiu ≤4,90·10⁻⁹ i tancament escalat ≤1,78·10⁻⁵. El resultat
corrobora les etiquetes modals heretades dins del subconjunt auditat.

## Pilot ACTIVSg2000

Experiment independent del manuscrit IEEE 118. Els seus diagnòstics,
resultats i execucions queden fora d'aquest manuscrit.

RAW sintètic original `stability_analysis/stability_analysis/data/raw/ACTIVSg2000.RAW`,
2000 busos i 60 Hz. El motor importa 3750 elements elegibles, que donarien
7.029.375 parelles N−2. Primer només prova un N−1: cas 1 de la BD del
pilot, tall de la línia `1001_1064_1`, amb el circuit paral·lel en servei.
Job 50008375 a gp_debug, 1 node, 16 CPU sol·licitades, màxim 2 h, un fil
natiu i un mode dominant. BD i logs a
`outputs/validation/activsg2000_CAEQKKjM/debug/`. Slurm: completat en
16 min 41 s, codi 0. El cas ha trigat 939,79 s, manté una illa i el PF
convergeix. La ruta modal ha desat `small_signal_error` per
`ZeroDivisionError: float division by zero`, sense modes. Els logs actuals
només contenen el diagnòstic desat, sense traça de l’excepció.
Repetició del mateix ID amb traça completa al job 50009721 (gp_debug,
1 node, 16 CPU, 2 h), al directori
`outputs/validation/activsg2000_CAEQKKjM/trace_wKZoo3ru/`. Crida el
mateix camí modal des del procés local del pipeline i escriu la traça
abans que es capturi l’excepció, amb una BD i memòria cau independents.
Completat en 17 min 38 s, mateix `small_signal_error` amb el flux convergit.
`trace-50009721.err` situa la divisió per zero a `build_emt_problem`,
en avaluar un paràmetre dinàmic inicial a t=0 (`emt_problem_template.py`,
`_initialize_runtime_parameter_values` → `symbolic.py`, `BinOp.eval_uid`).
La integració EMT i Arnoldi encara no han començat. Els reproductors
actuals són 50011130 (tall) i 50011131 (cas base) a gp_debug amb prefix
`d_`. Els intents anteriors, 50010472–50010473, 50011030–50011031 i
50011117–50011118, s'han cancel·lat.
Capturen l’expressió, l’índex, el valor i l’origen dels operands, amb
un node per job i el motor original. Manifest i diagnòstics sota
`outputs/validation/activsg2000_CAEQKKjM/detail_6PscHPb5/`.
Els dos jobs han acabat (tall: 21 min 59 s; base: 24 min 7 s). Tots
dos reprodueixen la divisió per zero abans d’integrar EMT: la càrrega
`5280_1` té P=Q=0 al RAW, i la inicialització de `R_A` avalua
`Vm_safe² / (3 * Pl0_A)` amb `Pl0_A=0`. El flux convergeix i no es
calculen modes. Prova del filtre EMT de càrregues completament nul·les
en una còpia del pipeline sota
`outputs/validation/activsg2000_CAEQKKjM/zero_load_CN6Yj6KQ/`. La prova
local selecciona per ometre només `5280_1`, `5340_2` i `5425_2` i conserva
càrregues reactives, ZIP i amb injecció per fase. Validació integrada a
`gp_debug`: 50014904 (tall) i 50014905 (cas base). Tots dos van arribar
a la ruta modal després del flux convergit i van esgotar el límit de 2 h.
Els logs només marquen l’entrada a EMT; no permeten confirmar que
el muntatge hagi acabat ni localitzar la fase lenta. Pendent fer una
prova amb marques per fase i més marge abans de provar dos nodes.
A petició de l’usuari, reenviats a `acc_bsccs` amb un node i 48 h:
50037808 (tall) i 50037809 (base), sense demanar GPU. Mesuren el progrés
per fase EMT/Floquet i escriuen una traça de pila cada 15 min. Manifest
a `outputs/validation/activsg2000_CAEQKKjM/acc_phases_EVOpF9d7/jobs.tsv`.
Els dos intents ACC es van cancel·lar mentre esperaven. Job actual:
50081550, només cas base, 1 node i 12 h a `gp_bsccs`, amb el mateix
registre per fase i traça periòdica. Manifest a
`outputs/validation/activsg2000_CAEQKKjM/gpp_phases_bvUryWmF/jobs.tsv`.
Decidir si es repeteix el tall un cop revisat el resultat del cas base.

## Criticitat directa per nivell

L'usuari vol distingir els elements crítics en N−1 dels que ho són
en N−2. El 100% heretat del paper és un resultat del cribratge, amb
poc poder per discriminar els components del 118. La nova fase avalua
separadament els 239 N−1 i els 28.441 N−2 del RAW original, sense
assignar-los el diagnòstic de l'antecedent i sense canviar les dades.

`validation/static_census.py` llegeix el checkpoint en mode readonly.
Desa topologia, demanda fora de l'illa de referència, PF equilibrat,
límits de tensió i límits de càrrega de branca quan són disponibles.
Compara les violacions de tensió amb les del cas base. Genera
`cases.csv`, `elements_n1.csv`, `elements_n2.csv` i `summary.json`.
La demanda fora de referència no equival a demanda no servida. Al RAW
118 no hi ha cap límit tèrmic positiu entre les 186 branques del model
i el cas base ja té una violació de tensió al bus 38. El cens estàtic
deixa l'estabilitat EMT/Floquet pendent.

Pilot a gp_debug 49920630 completat en 23 s, 33 casos i 7,67 s de
càlcul. 25/29 N−2 amb flux convergit i almenys una violació de tensió,
2 illes i 2 PF no convergit. Mostra de validació, no extrapolar la
classificació al catàleg. Fitxers a
`outputs/validation/ieee118_static_pilot_gpmTjASZ/`.
Quatre controls amb la comparació final contra el cas base verificats.
La comprovació directa dels nou N−1 amb illes troba demanda nominal
fora de l'illa de referència només en tres talls: 110_112_1 (25 MW),
12_117_1 (21,23 MW) i 85_86_1 (21 MW). El manuscrit presenta el
contrast com a demanda separada. El màxim exponent N−1 correspon
a 55_56_1 (+91,30 s⁻¹), seguit del trafo 65_66_1 (+35,19 s⁻¹).
Aquests dos ordres mesuren impactes diferents.

Cens complet 49920686 a gp_bsccs, 1 node, motor 11ce9bd95, 57m45s
i sortida 0. Fitxers a `outputs/validation/ieee118_static_full_mt0u6tFp/`.
Verificats els 239 N−1 i les 28.441 parelles úniques N−2. Amb criteri
relatiu al base, N−1: 207 passen, 22 noves violacions de tensió, 9 illes,
1 PF no convergit. N−2: 21.185 passen, 4.794 noves violacions, 2.180 illes
i 282 PF no convergits. Cap diagnòstic estàtic no resolt. Entre les 21.321
parelles en què tots dos talls simples passen els controls estàtics,
296 presenten problemes directes (70 illes, 3 PF i 223 tensions).

`ranking.csv`, `ranking.svg` i `interactions.svg` desats al cens. Hi ha
12 components empatats amb 239/239 problemes. La taula III mostra els deu
primers índexs globals, els deu més alts per tipus i els dotze empats amb el
diagnòstic N−1 i el company N−2 que deixa més demanda nominal fora de
l'illa de referència. Entre els que passen
en N−1, les línies 70–71 i 71–72 encapçalen l'índex amb 78/239 (32,6%).
Limitant la comparació a companys que també passen els controls N−1,
cadascuna té 46/206 (22,3%). El manuscrit recull l'índex, la taula amb
companys i la figura d'interaccions. El pipeline genera
automàticament el gràfic de freqüència i impacte amb el cens complet
(\`frequency_impact.svg\`). La figura del paper destaca el generador
G-10_1, els 110 MW de la parella L-77_78_1/L-79_80_1 i el contrast
N−1/N−2 de la línia L-110_112_1. La cobertura modal dels N−2 és
selectiva. Pilot EMT/Floquet a gp_debug amb tres N−2 que passen el cens
estàtic i tenen els dos N−1 amb criteri estàtic relatiu satisfet.
Cas 20296 (línies 70–71 i 70–74, job 49927920), 26721 (generador 4_1 i trafo
63–59, job 49927922) i 26728 (generadors 6_1 i 8_1, job 49927925).
Els dos últims no tenen cap violació de tensió al PF del cens. Són
contrastos seleccionats per tipus, sense inferència estadística.
Validador a 600 passos, un mode, tangent DAE consistent, StructuralCompiled/off
i sortides independents a `outputs/validation/ieee118_id<ID>/`. Abans
d'enviar, `fetch origin master` va confirmar que 11ce9bd95 seguia sent
el HEAD remot de VeraGrid_TenSyGrid. Els tres jobs han completat amb
sortida 0. Tots tres casos connectats, flux i captura EMT convergits,
i un mode creixent verificat en cada cas. Exponent, residu relatiu i
temps Slurm: 20296 +31,91132 s⁻¹, 2,80e-11 i 7m50s; 26721 +31,95585 s⁻¹,
3,08e-11 i 11m35s; 26728 +29,37597 s⁻¹, 3,02e-10 i 10m06s.
Tancament escalat d'estats entre 1,47e-5 i 1,56e-5. Els contrastos
estan incorporats al manuscrit i el PDF compila en 8 pàgines.
La mostra es va seleccionar per tipus i no dona una taxa modal de N−2.

Primers contrastos directes mentre corria el cens: el parell 240,
circuits 1–2 i 1–3, forma illes amb 54,14 MW de demanda fora de l'illa
de referència, tot i que els dos N−1 passaven el criteri estàtic relatiu
al base. El parell 414, línia 1–2 i generador 4_1, passa les comprovacions
estàtiques disponibles. Verificar-ne l'estabilitat directament al job
49921959 a gp_debug, 600 passos, un mode Arnoldi, motor 11ce9bd95, amb
resultats separats a `outputs/validation/ieee118_id414/20261209T142847Z_1441876/`.
El 49921959 ha completat en 11m19: xarxa connectada, PF i captura EMT
convergits i mode creixent +30,90013 s⁻¹ (residu 1,16e-10 i
tancament escalat 1,38e-5). És un cas que passa els controls estàtics
disponibles però presenta creixement modal. Són casos d'exemple,
amb els resultats del cens complet documentats més amunt.

La figura del paper s'ha preparat a `validation/plot_criticality.py`.
L'opció principal genera barres de fracció total, tram ratllat pels
casos oberts, diagnòstic N−1 i un CSV per element amb pitjor company.
El denominador és un N−1 més els 238 N−2. Es compten illes, PF no
convergit i violacions noves de tensió respecte del base. El pitjor
company es tria per etapa (illes, PF, tensió) i magnitud dins de la
mateixa etapa. En empat es compten tots i es mostra un representant,
amb preferència pels casos en què els dos N−1 passen. La taula conserva
l'ID, l'impacte i la unitat. Els exponents modals queden fora d'aquest
índex estàtic.

Des de l'arrel executar `python3 -m validation.plot_criticality --census
outputs/validation/ieee118_static_full_mt0u6tFp --out /ruta/criticitat.pdf`.
Amb `--view interactions` es pot recuperar la figura complementària:
MW separats en N−1 i problemes addicionals entre 207 elements amb N−1
connectat, PF convergit i sense violacions noves de tensió. Tots dos
gràfics requereixen el catàleg complet. Denominadors, empats, intervals
i format PDF/CSV comprovats amb un cas de prova.

## Resultats de Slurm i punt de represa

49836297 completat en 9 s a `gp_debug`. Topologia dels 239 N−1 del 118
amb el mateix comptador d'illes del pipeline i motor 11ce9bd95. Hi ha
9 talls que formen illes (IDs 13,18,114,135,138,173,174,238,239) i 230
N−1 connectats. Les 9 fallades topològiques impliquen 2.106 N−2 únics
(7,40% dels 28.441); en resten 26.335 abans de PF i modes. La BD
original s'ha llegit sense escriure-hi. `ISLANDING_N1` i `TOPOLOGY_CENSUS` a
`outputs/validation/ieee118_n1_topology_vdEHDrK0/slurm-49836297.out`.

49836328 completat en 36 s a `gp_debug`. Dels 230 N−1 connectats, 229
superen el PF equilibrat i un no convergeix (ID 104, línia 65–68 circuit
1, error reportat 16,03). No hi ha excepcions. Afegeix 229 N−2 al filtre
dels 2.106 que ja queden fora per illes. En total s'eviten 2.335/28.441
N−2 (8,21%) abans d'EMT i dels modes. Resten 26.106 parelles candidates
pendents del resultat modal dels N−1; contacte amb VeraGrid pendent.
`N1_PF_STOP` i `PF_CENSUS` al log
`outputs/validation/ieee118_n1_topology_vdEHDrK0/pf-49836328.out`.

49836373 a `gp_debug` comprova el pilot modal en set N−1 connectats
amb PF convergit. Inclou el control ID 1 i sis casos nous (IDs 59 i 117
línies, 194 i 212 generadors, 232 i 235 transformadors). S'han triat
per terços d'ID de cada tipus després d'excloure els casos ja provats
i els N−1 descartats a topologia/PF. No és una mostra aleatòria. Motor
11ce9bd95, 1 node, worker=8, CU=4, memòria cau d'inicialització separada.
Còpia de la BD i log a `outputs/validation/ieee118_n1_modal_pilot_zZ6Qti81/`.
Revisar els set resultats i el residu de cada mode. El pilot detecta
creixement; els casos amb mode no creixent queden pendents de verificació.
Completat en 22m19, amb 7/7 resultats desats i modes creixents entre
+31,49 i +35,19 s⁻¹, residu màxim 6,62e-11. L'ID 1 reprodueix l'exponent
de referència amb una diferència absoluta d'1,51e-10 s⁻¹. Aquests set
talls, sumats als nou d'illes i a l'ID 104 de PF, permeten saltar 3.910
N−2 únics segons la regla condicionada (tots amb motor 11ce9bd95).

49837345 completat en 4m08 a `gp_debug`. A l'ID 1, l'operador costa
121,33 s: 600 avaluacions del jacobià en 117,44 s (96,8%) i 600
factoritzacions LU en 3,84 s. Mateix motor i model. Exponent
+32,0773457603 s⁻¹, residu 6,61e-11. El pilot 49836373 mostra una
mediana de 120,62 s per a l'operador i 9,04 s per a Arnoldi.
`OPERATOR_PROFILE` i `CASE_RESULT` a
`outputs/validation/ieee118_n1_modal_pilot_zZ6Qti81/profile-49837345.out`.
Revisió del backend StructuralCompiled: el patró CSC i el buffer numèric
del jacobià ja es reutilitzen a cada pas. Amb warmup Off, el recorregut
generat d'AD per colors es fa en Python i emplena aquest buffer. El perfil
mesura el conjunt d'avaluació i escriptura de coeficients. Si cal un canvi
de backend o compilació costosa, mantenir el flux validat per al paper i
deixar aquesta optimització fins que hi hagi una prova petita i controlada.

49838621 completat en 28m36 a `gp_debug` amb nou N−1 connectats i amb PF
convergit (IDs 44,87,131,189,203,216,231,234,236). Tres casos per tipus,
triats per quartils d'ID després d'excloure els ja avaluats i els
descartats a topologia/PF. Mateix motor i configuració que 49836373,
còpia de la BD i logs a `outputs/validation/ieee118_n1_modal_batch_9NzqWgzT/`.
Nou N−1 amb mode creixent, entre +27,99 i +33,32 s⁻¹.

BD de producció del 118:
`outputs/validation/ieee118_n1_checkpoint_Luh6Tx3I/results.db`.
El job 49861675 ha completat en 5h19m15s i ha desat els 212 N−1 pendents
(19.034,13 s de processament i 1,64 s de persistència, un 0,009%).
Medianes de tasca: 316,78 s per a 161 línies, 501,57 s per a 47
generadors i 276,54 s per a quatre transformadors. El manuscrit
incorpora aquests temps de producció. Logs a
`n1_production_9hVfsEUB/` dins del checkpoint. El primer intent
49839278 havia fallat a l'arrencada del worker COMPSs sense cap resultat.

N−1: 9 illes, 1 PF no convergit, 228 modes creixents (+27,92 a
+91,30 s⁻¹) i 1 no resolt (ID 202, generador 65_1, desequilibri EMT).
N−2: el llançador local amb `--pending --n2-conditioned` ha registrat
28.441 fallades heretades (2.106 illes, 229 PF i 26.106 modes) i zero
N−2 elegibles per a simulació. Els pilots puntuals N−2 són independents.
Cobertura diagnòstica sota la política: 28.679/28.680 (99,9965%).

Informes finals al subdirectori `risk_analysis/` del checkpoint.
Els 239 elements tenen noms o codis. Els 238 resolts donen una fracció
de fallades del 100% a tots dos nivells. Per a 65_1, N−1 és [0%,100%],
N−2 és 100% i el total és [238/239,1]. L'índex satura a N−2 perquè
totes les parelles són fallades sota la política d'herència.
El manuscrit incorpora els recomptes i els resultats de risc. La figura
`paper/figures/ieee118_screening.pdf` usa els 118 busos i les 186 branques
actives del RAW original, amb disposició topològica. Els 11 talls destacats
s'han verificat amb els codis del checkpoint.
Les fonts de les dues figures del manuscrit són SVG vectorials a
`paper/figures/`. Latexmk usa CairoSVG per generar els PDF locals que
llegeix pdfLaTeX. Git només inclou els SVG.

Els identificadors de commits es conserven al protocol i al context
de reproducció. El manuscrit indica quan s'han usat versions diferents
del motor entre experiments.

Títol de treball: *Task-Based N–1 and N–2 Contingency Analysis:
An IEEE 118-Bus Case Study*.

Alexandre Gràcia-Calvo confirma que el manuscrit actual revisa el seu
preprint públic arXiv:2512.08465, que mai va enviar a cap revista.
La introducció identifica la primera versió i els canvis de mètode.
Els resultats d'OPF i STAMP, el recompte de parelles ordenades i les
mesures a Nord4 pertanyen a la primera versió.

Amb aprovació d'Alexandre, la bibliografia s'ha reduït de 26 a 18
entrades, totes citades en ordre d'aparició. STAMP cita l'article
publicat (10.1109/OAJPE.2026.3726306). S'han incorporat Garcia et al.,
Lehoucq et al., Ni et al., Kaplunovich i Turitsyn, i Cheah-Mane et al.
El manuscrit documenta MareNostrum 5 GPP i distingeix les revisions del
motor dels benchmarks i del càlcul N−1. PDF IEEE recompilat i verificat.
Després s'ha incorporat Iraola et al., HP2C-DT (2026), com a precedent
d'escalabilitat COMPSs a MN5 per a la generació de dades d'estabilitat.
També s'han incorporat Thams et al., Weckesser i Van Cutsem, i Zhou
et al. per a petit senyal N−k, cribratge dinàmic i probabilitats
conjuntes. GridPACK i Chen et al. situen el paral·lelisme i el balanç
de càrrega, i Hoefler i Belli fonamenten el protocol de rendiment.
El paper diferencia la poda de tasques del speedup amb una càrrega
fixa. La bibliografia té 25 entrades ordenades per primera aparició.

Rendiment revalidat amb `validation.benchmark_report` i `sacct` per als
jobs 49831901/49831902: mateixos 14 diagnòstics i motius, els 10 modes
coincideixen (distància màxima 0), i els temps Slurm són 2.278/1.174 s.
La persistència suma 0,091/0,086 s. El manuscrit distingeix aquest temps
de paret del processament (2.237,96/1.133,78 s). En aquest pilot,
optimitzar SQLite té poc marge. Cada configuració té una sola repetició.
Per al primer experiment multinode, usar una càrrega fixa amb prou casos
modals per ocupar els workers de dos nodes. Comparar un i dos nodes
amb les mateixes opcions i comprovar els resultats abans d'afegir-ne més.
El protocol de `validation/PERFORMANCE.md` fixa els 16 IDs modals i
inclou la comanda dels jobs d'un i dos nodes, amb una instantània
comuna, còpies i memòria cau separades. Sintaxi i arguments validats
sense enviar els jobs de la cua general. El job 49841639 de diagnòstic,
a gp_debug, prova el tracing amb un únic N−1 modal (ID 231) i motor
11ce9bd95. Completat en 4m47. L'exponent +32,00686519360764 s⁻¹
coincideix amb el de referència amb diferència 8,2e-12 s⁻¹, residu
3,19e-11 i tancament 1,54e-5. Extrae ha creat els paquets de mestre i
worker i `compss_gentrace --keep_packages=true` ha generat la traça
Paraver. Els comptadors PAPI de maquinari no eren disponibles. Logs,
còpia de la BD i paquets a `outputs/validation/ieee118_trace_check_n8jcFRMG/`.
El temps amb tracing queda fora del benchmark. Alexandre ha autoritzat
la parella a gp_bsccs: 49842064 (1 node) i 49842065 (2 nodes), amb 16
CPU i 16 slots de worker per node, CU=4, 120 min, sense tracing i motor
11ce9bd95. Mateixos 16 IDs i còpies de la mateixa instantània a
`outputs/validation/ieee118_multinode_yRrjuF6w/{1node,2node}/`.
Tots dos pilots van completar 16 casos amb el mateix diagnòstic de mode
creixent. La diferència màxima d'exponent va ser 2,83e-10 s⁻¹ i el residu
relatiu màxim 6,66e-10. El temps de processament va baixar de 913,24 a
475,06 s (1,92×, 96,1% d'eficiència), i el temps Slurm de 1.237 a 547 s.
Slurm registra un worker completat a cada node del pilot de dos nodes.
És una execució per configuració. La producció té la seva BD independent.
Les assignacions sumen 0,344 i 0,304 node-hores. El protocol fixa el
següent benchmark a 32 casos confirmats i tres repeticions cadascuna
a un i dos nodes, amb una nova base d'un node per a la mateixa càrrega.
La llista definitiva de 32 IDs és a `validation/PERFORMANCE.md` i està
validada contra la BD final. Sis execucions enviades a gp_bsccs amb 120 min,
motor 11ce9bd95, 16 CPU per node, CU=4, un fil natiu i sense tracing.
Jobs d'un node: 49880039, 49880042, 49880043. Jobs de dos nodes:
49880040, 49880041, 49880044. Cada execució té una còpia i una cau
independents a `outputs/validation/ieee118_b32_1pzZ9ds5/`; `jobs.tsv`
relaciona job, repetició, nodes i directori. `validation.benchmark_report
--manifest` valida els logs i calcula el resum per node amb Slurm.
Els sis jobs van acabar el 9/12, 32/32 desats a cada execució. Medianes
de processament 1.758,94 s i 898,62 s (1,96×, 97,9%); rangs
1.757,78–1.762,53 i 897,13–914,64 s. Medianes Slurm 1.798 i 944 s,
equivalents a 0,4994 i 0,5244 node-hores. Els 32 diagnòstics concorden
en totes les execucions i la distància modal màxima entre qualsevol
parell de repeticions és 3,00e-10 s⁻¹. Resultats incorporats al manuscrit.

49835668 ha completat en 4m49 a `gp_debug` amb la regla anterior. Ha
calculat 12 N−1 i 36 N−2, i n'ha deduït 30 per illes. BD de prova, logs i
informes a `outputs/validation/ieee9_conditioned_s3sUjSYa/`. Els N−1 es
poden reutilitzar per validar la regla definitiva, que salta també els
dobles talls derivats de N−1 no resolts o amb fallada de PF o modes.
Reexecució local del filtre sobre una còpia temporal, reutilitzant els
resultats dels workers de la prova real: 28 de 66 N−2 elegibles, 30 amb
illes inferides i 8 no resolts derivats de l'ID 10. S'estalvien 38
simulacions N−2 en aquesta mostra. No és una mesura de temps.

L'ID 10 del 9 obre `gen 0`, l'única injecció del bus de referència. El
49836225 confirma que el PF encara el tracta com a slack i calcula
+71,79 MW i +10,17 MVAr amb zero injeccions actives. El corrent de slack
calculat arriba a 1,015 p.u. en les mostres del validador, coherent amb
el residu EMT logat (1,02). Mateix patró que el cas 202 del 118. Log
`outputs/validation/ieee9_conditioned_s3sUjSYa/pf-49836225.out`.

El pipeline9 anterior (49578350) va fallar a l'arrencada perquè COMPSs va
separar el nom del grid pels espais. Amb la BD9 encara absent, el 5/12 s'ha
rellançat com a 49769380 amb el grid per defecte de config.py. Els tres jobs anteriors
del 118 amb 2 h (49578526, 49578581 i 49578813) han esgotat el temps.
49578526 no ha desat cap resultat. La BD118 conserva 28.680 files amb
`isolated_buses` i zero resultats modals.

Amb StructuralCompiled i warmup desactivat, tots dos casos base del 118
han completat la captura temporal: 601 i 1.201 mostres, amb 2,64 s i 3,03 s
de construcció del solver, respectivament. Han esgotat el temps després
d'iniciar el càlcul modal. Els diagnòstics posteriors 49620295 i 49620318
han construït l'operador (2.900 × 2.900) en 145 i 122 s respectivament.
Amb Krylov 30 i 80, cap job acaba en 2 h: últimes mostres de 19.346 i
23.833 aplicacions de l'operador. Aquestes consumeixen més del 99,9% del
temps mesurat dins d'ARPACK en totes dues proves. Prioritzar el cost per
aplicació i el nombre d'aplicacions abans de tornar a escalar el catàleg.

| Job | Càlcul | Cua / límit | Sortida |
| --- | --- | --- | --- |
| 49578526 | Repetició BD118 ID1, --skip-risk | gp_debug /2h | outputs/logs/compss/compss-49578526.out i .err |
| 49578350 | Pipeline9 completa des de zero, informes inclosos | gp_bsccs /8h,1node8CPU | outputs/logs/compss/compss-49578350.out i .err |
| 49578282 | Base9 StructuralCompiled, warmupOff | gp_debug /2h | outputs/validation/ieee9_base/20261201T164426Z_2748383/ |
| 49578325 | Base9 StructuralAD de referència | gp_debug /2h | outputs/validation/ieee9_base/20261201T164620Z_2762915/ |
| 49578581 | Base118 StructuralCompiled, warmupOff | gp_debug /2h | outputs/validation/ieee118_base/20261201T165414Z_2810982/ |
| 49578813 | Base118 StructuralCompiled/off,1200passos | gp_debug /2h | outputs/validation/ieee118_base/20261201T165712Z_2826172/ |
| 49620295 | Diagnòstic modal del base118, StructuralCompiled/off, 600 passos | gp_debug /2h | outputs/validation/ieee118_base/20261202T101020Z_1923811/ |
| 49620318 | Mateix diagnòstic amb espai de Krylov de 80 vectors (referència de 30) | gp_debug /2h | outputs/validation/ieee118_base/20261202T101145Z_1941184/ |
| 49769379 | Base118 amb espectre dens, StructuralCompiled/off, 600 passos | gp_debug /2h | outputs/validation/ieee118_base/20261205T165223Z_1893140/ |
| 49769380 | Pipeline9 amb grid per defecte | gp_bsccs /8h,1node8CPU | outputs/logs/compss/compss-49769380.out i .err |
| 49769451 | Refinament dens a 1.200 passos condicionat al resultat de 49769379 | gp_debug /2h | outputs/validation/ieee118_base/refinement_1200_EbBORP4Z/ |
| 49770096 | Base118 dens a 600 passos amb tangent consistent del DAE | gp_debug /2h | outputs/validation/ieee118_base/20261205T172215Z_1958243/ |
| 49771390 | Contrast temporal EMT del dominant del base118, 600 passos | gp_debug /2h | outputs/validation/ieee118_base/20261205T182145Z_2077901/ |
| 49771689 | Primer pilot IEEE118: ID 1, línia índex 0, espectre dens i tangent consistent, 600 passos | gp_debug /2h | outputs/validation/ieee118_id1/20261205T183340Z_2095716/ |
| 49771718 | Pilot IEEE118: ID 176, generador índex 0, mateixa configuració | gp_debug /2h | outputs/validation/ieee118_id176/20261205T183436Z_2097088/ |
| 49771720 | Pilot IEEE118: ID 229, transformador índex 0, mateixa configuració | gp_debug /2h | outputs/validation/ieee118_id229/20261205T183438Z_2097201/ |
| 49828447 | IEEE118 ID 1, ARPACK amb un mode, configuració tangent idèntica | gp_debug /2h | outputs/validation/ieee118_id1/20261207T104353Z_3658535/ |
| 49828448 | IEEE118 ID 176, ARPACK amb un mode | gp_debug /2h | outputs/validation/ieee118_id176/20261207T104353Z_3658546/ |
| 49828449 | IEEE118 ID 229, ARPACK amb un mode | gp_debug /2h | outputs/validation/ieee118_id229/20261207T104353Z_3658554/ |
| 49829193 | Pilot PyCOMPSs, IDs 13,104,1,176,229 i `--pilot-dominant` | gp_debug /2h, 1 node, 8 CPU, CU=4 | outputs/logs/compss/compss-49829193.out i outputs/validation/ieee118_dominant_compss_yZmnVCVe/pilot.db |
| 49829613 | Lot fix de rendiment, 14 casos del 118 | gp_debug /2h, 1 node, 8 CPU, CU=4 | outputs/logs/compss/compss-49829613.out i outputs/validation/ieee118_dominant_benchmark_MskeAnO6/results.db |
| 49831901 | Mateix lot de 14, una tasca simultània prevista | gp_debug /2h, 1 node, 8 CPU, worker=4, CU=4 | outputs/logs/compss/compss-49831901.out i outputs/validation/ieee118_dominant_cu4_0nrEKQJ1/results.db |
| 49831902 | Mateix lot de 14, dues tasques simultànies previstes | gp_debug /2h, 1 node, 8 CPU, worker=8, CU=4 | outputs/logs/compss/compss-49831902.out i outputs/validation/ieee118_dominant_cu8_dfTnLIEt/results.db |

El 49829613 ha acabat en 37m38 i ha confirmat 14/14 resultats. Deu
dominants creixents (28,04–33,19 s⁻¹, residu màxim 9,39e-10), una illa
dividida i un PF no convergit. Els IDs 202 i 28008 són desconeguts,
amb rebuig d'inicialització periòdica (residus 64,5 i 64,7). Tots dos
desconnecten el generador índex 26. És una coincidència per diagnosticar,
no prova de causa. Cobertura de la mostra: 12/14 (85,7%).
Contrast de la poda a partir de resultats ja desats: el N−2 28647
(les N−1 231 i 234), amb motor 11ce9bd95, confirma per càlcul directe
un mode creixent coherent amb la fallada modal heretada. En el lot
49829613, el N−2 28008 (N−1 202 i 233) quedà sense diagnòstic modal
directe (rebuig d'inicialització). El 233 té un mode creixent al mateix
lot, de manera que la regla donaria fallada heretada en aquest exemple.
Tots dos exemples són seleccionats i documentats al manuscrit. La BD
de represa de producció no s'ha actualitzat amb els resultats del lot.

49881954 a gp_debug, 1 node i 2 h: contrast directe de l'N−2 17950,
obertura dels dos circuits 56–59 (N−1 93 i 94, exponents +32,11489
i +32,11975 s⁻¹). La BD de producció assigna fallada modal heretada.
El validador llegeix la mateixa definició en mode readonly i executa
PF equilibrat, StructuralCompiled/off, 600 passos, tangent consistent
i un mode Arnoldi amb motor 11ce9bd95. Resultats independents a
`outputs/validation/ieee118_id17950/20261208T124533Z_790063/`.
Completat en 8m11: una illa, PF i captura EMT convergits, exponent
+32,18081064 s⁻¹, residu relatiu 4,81e-11 i tancament escalat 1,56e-5.
El càlcul directe coincideix amb el diagnòstic heretat en aquest parell
de circuits en paral·lel. El manuscrit incorpora aquest contrast.

49831901 i 49831902 completats amb motor `bac1b901c`, una i dues tasques
simultànies, respectivament, en un node de 8 CPU. Tots dos confirmen 14/14
resultats, amb diagnòstics i motius idèntics en tots els casos i els deu
exponents complexos idèntics. Cobertura de la mostra 12/14. Temps de
processament 2.237,96 i 1.133,78 s (1,97×); temps Slurm 37m58 i 19m34
(1,94×). Cada directori de memòria cau d'inicialització va començar buit
i conté deu fitxers després de la prova. Una parella per configuració,
concurrència dins d'un node. No és escalabilitat multinode.

49833488 completat en 44 s amb només l'ID 202, a `gp_debug`, motor
`11ce9bd95`. El PF equilibrat convergeix en una illa, però el validador
periòdic rebutja el DAE abans de la simulació i els modes, amb residu
màxim 64,51356. Les tres files algebraiques 3826–3828 (índex zero) tenen
els residus més alts a les quatre fases. Són sumes de corrents dels
terminals de branca `if_*` i `it_*` en A/B/C. Falten els UID i la
correspondència a bus i elements concrets per establir la causa.
Log i script a `outputs/validation/ieee118_id202_11ce9bd95_gxPHUrTX/`.
La prova ha llegit la BD original sense actualitzar-la.

49834009 completat en 1m34. Compara l'ID 202 i la xarxa base del 118 amb
el mateix motor i configuració. A l'ID 202, les tres files de més residu
són les equacions A/B/C del bus 65 (MUSKNGUM, 345 kV). Sumen quatre
corrents distints de 38–65, 64–65, 65–68 i del transformador 65–66,
tots amb circuit 1. Els busos 65 i 66 comparteixen nom però tenen codi i
tensió nominal diferents. El control base passa el mateix validador a les
quatre fases, amb residu final 1,32e-10 i màxim al bus 65 de 2,49e-14.
El job llegeix la BD en mode readonly i acaba abans d'integrar o calcular
modes. Registres `ROW`, `INIT` i `CHECKED` a
`outputs/validation/ieee118_kcl_L2x9hg4f/slurm-49834009.out`.

49834370 completat en 8 s. Confirma que l'ID 202 obre el generador
65_1, únic dispositiu d'injecció del bus 65. El PF equilibrat manté el
65 com a únic slack i convergeix, amb injecció neta −4.522,50 MW i
+1.290,40 MVAr segons el conveni de Sbus. La mateixa potència surt de
la suma dels quatre terminals. Convertint aquest fasor a ABC amb la
referència unitària i el conveni EMT del motor es reprodueix el residu
KCL de les 12 mostres (3 fases × 4 angles), amb diferència màxima <1e-8
p.u. El corrent de slack del PF no té cap element d'injecció corresponent
al DAE del cas 202. Cap canvi a slack, dades físiques, motor o BD.
Log a outputs/validation/ieee118_kcl_L2x9hg4f/pf-49834370.out.
Al cas base, el mateix log dona −4.533,05 MW i +1.682,08 MVAr al bus 65,
amb el 65_1 com a únic dispositiu d'injecció local. El RAW dona una
consigna de +513,39 MW i Qmax de 366 MVAr per a 65_1. La generació
activa consignada als altres busos és 9.173,56 MW per 3.727,07 MW de
demanda nominal. El 49839653 confirma el balanç del cas base en 11 s:
913,44 MW de pèrdues a les branques i diferència en el balanç <4e-11 MW.
Limitació física documentada al manuscrit. Log a
`outputs/validation/ieee118_kcl_L2x9hg4f/balance-49839653.out`.

49843433, control del cas base a gp_debug, 1 node i motor 11ce9bd95
del pilot N−1. RAW original 50 Hz, PF equilibrat, StructuralCompiled
amb warmup off, tangent consistent, 600 passos i un mode Arnoldi.
Sortides a outputs/validation/ieee118_base/20261207T182012Z_2010218/.
Completat en 6m44: exponent +32,07876384563686 s⁻¹, diferència
2,56e-10 s⁻¹ respecte de la referència densa consistent (49770096).
Residu 2,21e-11, tancament escalat 1,544e-5 i ARPACK amb 31
aplicacions (10,64 s). El manuscrit incorpora aquesta verificació
i aclareix que el mode del cas base ja és creixent i que
l'índex avalua la vulnerabilitat de l'estat postcontingència. Per
atribuir canvis a una fallada cal aparellar els modes amb el base.

49851914 a gp_debug, 1 node: refinament temporal del N−1 203, el
creixement més petit dels 16 casos modals confirmats (+27,98738549
s⁻¹ a 600 passos). Mateix RAW 50 Hz, motor 11ce9bd95, PF equilibrat,
StructuralCompiled/off, tangent consistent i un mode Arnoldi. 1.200
passos per període. Definició del tall del generador índex 27
verificada entre les dues BD. Desar diagnòstic a
outputs/validation/ieee118_id203/20261207T220243Z_2747091/.
Completat en 11m21. Exponent a 1.200 passos +27,98740076 s⁻¹
(diferència +1,526e-5 s⁻¹). Tancament escalat de 1,271e-5 a
3,172e-6 i residu final 4,02e-10. Mateixa dimensió de l'operador
projectat (2.121). El diagnòstic creixent es manté. Contrast guardat
al manuscrit com a refinament d'un N−1 seleccionat.

49881412 a gp_debug, 1 node i 2 h: refinament a 1.200 passos de l'N−1
89 (línia índex 88), amb motor 11ce9bd95, PF equilibrat,
StructuralCompiled/off, tangent consistent i un mode Arnoldi. És el
màxim del N−1 de producció a 600 passos (+91,30196876 s⁻¹, tancament
2,58e-5 i residu 1,82e-13). La definició del tall coincideix a les
dues BD. Sortides independents a
`outputs/validation/ieee118_id89/20261208T122104Z_705992/`.
Completat en 12m42. Exponent a 1.200 passos +91,30184492 s⁻¹
(canvi absolut 1,24e-4 s⁻¹), tancament escalat de 2,58e-5 a
6,47e-6 i residu final 5,30e-13. Mateixa dimensió de l'operador
projectat (2.136). Contrast incorporat al manuscrit.

49883201 a gp_debug, 1 node i 2 h: segon contrast del cas 89 a
600 passos. Reutilitza el pilot 28647 per comparar Arnoldi i
l'espectre dens reconstruït del mateix operador projectat. Revisa
exponent, distància, residu i dimensió al log
`outputs/validation/ieee118_id89_dense_M1Z4Yhf1/slurm-49883201.out`.
El worker llegeix la BD de producció en mode readonly i verifica el
commit del motor 11ce9bd95 abans de començar.
Completat en 15m56. Exponents +91,30196875990713 i
+91,30196875989235 s⁻¹, distància 1,48e-11 s⁻¹, residus
1,70e-13 i 5,57e-11, dimensió 2.136. Contrast incorporat al manuscrit.

49886570 i 49886571 a gp_debug, 1 node i 2 h cadascun, motor 11ce9bd95
i 600 passos. El primer valida el mode del cas 89 amb pertorbacions EMT
no lineals (`TEMPORAL_GROWTH=1`) i compara el multiplicador temporal
amb el de Floquet. Sortides a
`outputs/validation/ieee118_id89/20261208T151117Z_1168921/`.
El segon avalua directament l'N−2 28046, generador 66_1 i trafo 65–66
(N−1 203 i 235). El catàleg hereta fallada modal. Sortides a
`outputs/validation/ieee118_id28046/20261208T151117Z_1168927/`.
Els validadors llegeixen la definició i desen els resultats per separat.
Tots dos completats: 49886570 (9m05), multiplicador Floquet 6,20925
i error relatiu temporal màxim 1,45e-5; 49886571 (10m26), N−2
amb una illa, PF convergit i mode +30,97 s⁻¹ (residu 6,29e-11).
Tots dos contrastos consten al manuscrit.

49883954 a gp_debug, 1 node i 2 h: N−2 19632, obertura simultània
de la línia 65–68 (N−1 104, PF no convergit) i del trafo 68–69
(N−1 236, mode +33,32 s⁻¹). El filtre hereta el PF no convergit.
Contrast directe al mateix RAW amb motor 11ce9bd95, PF equilibrat,
StructuralCompiled/off, 600 passos i tangent consistent. Resultats
independents a `outputs/validation/ieee118_id19632/20261208T133142Z_932474/`.
Acabat en 15 s. Una illa i PF equilibrat no convergit. El validador
atura el cas amb una excepció explícita abans d'EMT, per això Slurm
registra FAILED. Coincideix amb el motiu heretat. Contrast al manuscrit.

49884200 a gp_debug, 1 node i 20 min: només topologia i PF per a l'N−1
104 i els cinc N−2 amb una segona branca incident a 65 o 68 i fallada
PF heretada (12255, 19365, 19502, 19631 i 19632). BD en lectura i
motor 11ce9bd95, sense EMT. Logs a
`outputs/validation/ieee118_pf_neighbor_X15ptFnH/`.
Completat en 14 s. El control 104 i els cinc N−2 mantenen una illa i
PF no convergit. Error del control 16,03, rang 16,20–20,38 als dobles.
El manuscrit recull el contrast local dels cinc talls.
49839789 completat en 10 s. La variant local `IEEE 118 Bus.RAW` té
118 busos, 54 generadors i PF convergit. El slack és al bus 69 amb
+513,86 MW i −82,42 MVAr dins dels límits reactius ±300 MVAr. És un
altre cas estàtic, amb EMT i viabilitat global encara sense verificar.
La variant REE importa 113 busos. Es manté el RAW original per als
experiments en curs. Log
`outputs/validation/ieee118_kcl_L2x9hg4f/raw-49839789.out`.
49839862 ha fallat abans de construir l'EMT de `IEEE 118 Bus.RAW`: la
configuració ZIP pròpia buscava `omega` al bloc pare. El template desa
`omega` i les potències de fase al bloc físic fill. Correcció local a
`contingencies/contingency.py`: cerca per jerarquia i setter natiu. S'ha
comprovat amb els 14 shunts fixos actius del RAW alternatiu i 73 tests.
El RAW NREL no té shunts fixos actius a l'importador i no passa per
aquesta correcció.

49840071 cancel·lat a petició de mantenir només el RAW original per al
118. El job repetia a `gp_debug` el cas alternatiu amb la correcció:
PF equilibrat, StructuralCompiled/off, 600 passos en un període,
tangent consistent i un mode Arnoldi, motor 11ce9bd95. El job gran i la
seva BD són independents. Logs a
`outputs/validation/ieee118_alt_base_YQu5udjb/`.
El RAW alternatiu declara 60 Hz i el NREL declara 50 Hz. El pas temporal
depèn de la freqüència de cada xarxa i el nombre de passos per període.
Al catàleg el cas és desconegut fins que es decideixi el criteri per a
pèrdua de la font slack. Proposar al report un diagnòstic explícit del PF
o de la inicialització, amb els valors mesurats.

La BD118 conté 239/28.680 definicions que obren el generador 65_1
(1 N−1 i 238 N−2). És un recompte de definicions, no un recompte de
rebuigs EMT. Per decisió de l'usuari, l'equip de VeraGrid s'encarrega del
problema de flux en desconnectar el 65_1. Aparcar-ne la investigació i
qualsevol correcció local. Conservar el diagnòstic no resolt verificat.

49834862 a gp_debug contrasta Arnoldi amb l'espectre dens per a l'ID
28647 (obertura dels transformadors índex 2 i 5). Executa el pilot amb
600 passos i tangent consistent, i reutilitza exactament el mateix
operador projectat en els dos càlculs amb motor 11ce9bd95. La BD es
consulta en mode readonly. Revisar ARNOLDI i DENSE_COMPARISON a
outputs/validation/ieee118_id28647_dense_pxOfdFl3/slurm-49834862.out.
El job ha completat en 14m56. Arnoldi: +32,4651916162 s⁻¹, 31 aplicacions,
residu 1,88e-11. Dens: +32,4651916166 s⁻¹, residu 1,27e-10. Diferència
3,45e-10 s⁻¹ amb el mateix operador (dimensió 2.133 i tancament 1,63e-5).

49829193 ha completat en 8m02, amb 5/5 resultats persistits. ID 13: dues
illes; ID 104: flux no convergit en una illa. IDs 1,176,229: exponents
dominants +32,0773457602, +30,9029585298 i +32,0663472766 s⁻¹,
diferència <9e-10 s⁻¹ contra els densos. Residus ≤1,15e-10 i 31
aplicacions per resolució, 8,9–9,1 s. Operador 123–124 s aproximadament.
49829613 enviat amb IDs 13,104,1,176,229,86,202,233,11009,17014,17047,
27519,28008,28647. Els nou casos afegits són els IDs centrals ordenats de
cada estrat (3 tipus N−1 i 6 parelles N−2) amb una illa i PF convergit a
les dades històriques. El càlcul torna a avaluar tots els casos. La mostra
avalua el flux i el rendiment, sense estimar cobertura global del catàleg.

El pilot fa servir el llançador normal de PyCOMPSs i una còpia SQLite.
IDs 13 i 104 són controls històrics d'illes i PF no convergit. Els altres
tres tenen referència densa. `--pilot-dominant` és optatiu, requereix IDs
i skip-risk, i fa una sola captura EMT amb StructuralCompiled/off, 600
passos i tangent consistent. Valida tancament (≤1e-4) i residu modal
(≤1e-8). Si el mode calculat no creix segons el llindar, desa l'exponent
amb estat `modal_dominant_unresolved`. No dona un veredicte estable només
a partir d'un mode. El mestre registra `DOMINANT_MODE_PERFORMANCE` per
separar fases i aplicacions, a més de `PROCESS_PERFORMANCE`. 67 tests
locals passats. Revalidar Slurm, els cinc resultats i els dominants abans
de preparar un conjunt més gran o una comparació de nodes.

El pilot dens ha completat els tres casos. Valors de màxim Re(λ), residu
relatiu màxim, tancament escalat i temps Slurm: ID 1 +32,07735 s⁻¹,
3,99e-9, 1,54e-5, 16m57; ID 176 +30,90296 s⁻¹, 8,09e-10, 1,38e-5,
21m17; ID 229 +32,06635 s⁻¹, 7,62e-10, 1,53e-5, 23m05. El log conserva
el resum d'ID 1. El directori `results/` d'aquest cas no s'ha pogut llegir
en la verificació del 7/12; els JSON dels altres dos estan disponibles.

Comparació completada amb `MODE_COUNT=1 PROFILE_MODAL=1 DENSE_MODAL=0` i
mateixos IDs, 600 passos, StructuralCompiled/off i tangent consistent.
Els tres jobs coincideixen en Re(λ) dominant amb diferència absoluta
≤1,15e-9 s⁻¹ i residus ≤1,07e-10. ID 1: 6m13, 1,06e-10; ID 176:
6m04, 5,48e-11; ID 229: 6m06, 2,83e-11. Cada ARPACK va fer 31
aplicacions (~9,2 s); construir l'operador encara costa ~120 s.
El següent pas és un pilot del pipeline PyCOMPSs amb aquesta opció modal
optativa i casos de retorn anticipat. No extrapolar els temps a l'espectre
complet ni als 28.680 escenaris.

El pilot usa `CONTINGENCY_ID=1 DENSE_MODAL=1 CONSISTENT_DAE_TANGENT=1
EMT_SOLVER=structuralCompiled COMPILED_WARMUP=off ./validation/run_base_case.sh 118`.
El validador llegeix la definició de la BD en mode readonly i desa el resultat
separadament. S'ha comprovat la selecció a SQLite, la CLI i la sintaxi.
En reprendre, revisar el log i comparar captura, tancament, modes i residus
amb el base118 consistent (49770096). A petició de l'usuari, ja s'han posat
en cua els casos índex 0 de generador i transformador, també N−1. Aquest
pilot cobreix els tres tipus d'element amb un cas cadascun. Els nous jobs
esperen pel límit d'un job simultani a gp_debug. Les sortides del validador
són separades de la via de producció i no actualitzen la BD.

El contrast `TEMPORAL_GROWTH=1` recupera un mode dominant real amb ARPACK
i tangent consistent, i en verifica el residu (≤1e-8). Recupera la component
algebraica amb el jacobià inicial i projecta les llavors al DAE no lineal
a fase zero. Comprova els residus d'inicialització i integra un període
amb el solver natiu per a ±1e-4 i ±5e-5. Compara les diferències centrals
en les mateixes coordenades tangents amb el multiplicador modal. La projecció
ha passat una prova local amb un DAE no lineal de solució coneguda.
49771390 COMPLETED 9 min 55 s. ARPACK (k=1) recupera μ=1,899470716
en 31 aplicacions i 11,33 s d'ARPACK (residu modal 1,61e-11). EMT aparellat
dona μ=1,899558384 per a 1e-4 i μ=1,899241862 per a 5e-5, errors relatius
0,00462% i 0,01205%. Exponents observats +32,08107 i +32,07274 s⁻¹
per +32,07876 s⁻¹ predit. Quatre residus inicials <1e-10. Error vectorial
projectat 0,14–0,19%. L'acord verifica el dominant en l'EMT no lineal
del mateix model a 600 passos i en un període, no amb un motor independent.
Els casos de k=12 tenien una altra configuració de tangent i un altre
objectiu espectral; no usar 31 aplicacions com un speedup controlat.

El 49770096 repeteix el 49769379 amb `CONSISTENT_DAE_TANGENT=1` al
validador. El log confirma la construcció de la tangent i la dimensió de la
base admissible. El JSON registra si s'ha aplicat i els residus dels modes
respecte de l'operador projectat. Comparar-lo amb el 600 original per aïllar
l'efecte de la tangent, i comparar separadament 600/1.200 amb les mateixes
opcions. Si el mode dominant és sensible a una d'aquestes decisions,
mantenir la interpretació física oberta i revisar el cas abans de llançar
contingències. L'opció nova és optativa i s'ha verificat la sintaxi i la CLI.

49769379 ha acabat en 24 min 46 s. A 600 passos, operador 2.900 × 2.900
(136,1 s), matriu densa (1.073,9 s) i diagonalització (13,3 s). Resultat a
`results/steps_600_settle_1.json`: PF i captura convergits, 601 mostres,
12 modes seleccionats, residu relatiu màxim 5,18e-14 i tancament escalat
dels estats 1,54e-5. El radi espectral és 1,8989763 i el màxim Re(λ) del
model discret és +32,06575 s⁻¹. El refinament 49769451 ha acabat en
39 min 26 s: radi 1,8992240, màxim Re(λ) +32,07227 s⁻¹, residu 6,10e-14
i tancament 3,86e-6 (quatre cops més petit). El canvi del dominant és
+0,00652 s⁻¹ (~0,020%). Les dues proves usen `consistent_dae_tangent=False`.
El 49770096 ha acabat en 17 min 19 s. Ha construït la base tangent
2.900 × 2.139 en 32,86 s i ha resolt l'operador projectat a 600 passos.
Resultat: radi 1,8994707, màxim Re(λ) +32,07876 s⁻¹ i residu relatiu màxim
5,86e-9. El caràcter creixent del dominant es manté amb totes dues proves
(refinament i tangent), amb canvis <0,0131 s⁻¹ respecte de la referència.
El contrast amb simulació EMT temporal pertorbada ha acabat amb acord
quantitatiu (49771390). El refinament conjunt de pas i tangent encara no
s'ha provat. El pas següent per al paper és un pilot de contingències del
118 que arribi al càlcul modal, amb resultats comparables i cobertura explícita.

49769380 ha completat en 3 min 13 s. La BD9 i els informes concorden:
53 fallades (48 illes, 4 PF no convergits i 1 inestabilitat modal), 14
estables i 11 desconeguts, cobertura 85,9%. Els 11 rebutgen la inicialització
periòdica del DAE. En 9 es desconnecta el generador 0 (residus 1,02–3,32).
En els altres 2 (IDs 42 i 57) els residus són 1,07e-6 i 1,60e-6. Aquest
rebuig té lloc abans de l'extracció modal. La BD i l'informe corresponen a
l'execució de referència. Investigar un cas de cada grup si cal desplegar
el diagnòstic d'inicialització. No reclassificar-los per la magnitud del residu.

El refinament espera que acabi 49769379. Comprova que el JSON de 600 passos
tingui captura convergida i 12 modes, residu relatiu màxim ≤ 1e-8 i error
escalat de tancament dels estats ≤ 1e-4. Aquest darrer llindar és un filtre
exploratori per decidir si s'executa, no un criteri d'estabilitat. Si passa,
registra les distàncies dels modes seleccionats a l'altre espectre, el radi
espectral, la part real màxima, els residus i el tancament a cada resolució.
Si manca el JSON o el filtre no es compleix, deixa constància al log i surt.

Astra ha completat la revisió. El 49769379 prova `DENSE_MODAL=1` al
validador. Construeix la matriu de monodromia aplicant l'operador natiu als
vectors de la base canònica. El driver selecciona els 12 modes dominants i
el validador comprova els residus amb l'operador original. El JSON desa
l'espectre complet i els multiplicadors seleccionats. Les 2.900 aplicacions
costarien uns 14–18 min segons els perfils d'ARPACK. Queden per mesurar
la diagonalització i el temps total. La rutina densa ha passat una prova
local amb espectre conegut i parell complex. La prova IEEE118 està enviada.
Revisar el tancament del cicle i els residus (objectiu inicial 1e-8). Si
passen, repetir amb 1.200 passos i emparellar els multiplicadors per detectar
modes quasi neutres sensibles al pas. Valorar una altra revisió d'Astra si
el refinament deixa dubtes o el càlcul dens troba un nou coll d'ampolla.

La comparació d'ARPACK és amb `KRYLOV_DIM=80 PROFILE_MODAL=1
EMT_SOLVER=structuralCompiled COMPILED_WARMUP=off ./validation/run_base_case.sh 118`.
Mateixos 600 passos i 12 modes. Comparar aplicacions de l'operador, temps total,
convergència i residus. Una dimensió més gran pot canviar el cost de cada
iteració. Si el retard és anterior a ARPACK, la dimensió no el resol.

El diagnòstic usa `PROFILE_MODAL=1` al llançador existent i registra els
missatges `modal profile:` al fitxer `.out` amb buidatge immediat. Mesura
la construcció de l'operador de Floquet i, si arriba a ARPACK, la durada i
el recompte d'aplicacions de l'operador. Conserva els paràmetres numèrics
del cas de 600 passos. Sintaxi i diff verificats; prova amb VeraGrid pendent.
En reprendre, si queda a la construcció de l'operador, mirar les avaluacions
del jacobià i les factoritzacions LU. Si entra a ARPACK, calcular el cost
per aplicació i comparar el temps acumulat amb el temps total d'ARPACK.
Si el driver retorna, comprovar també els residus del JSON abans d'escalar.

L’usuari ha acceptat explícitament arriscar una prova addicional abans de
tenir el resultat118:49578813 és refinament temporal de49578581 (600→1200),
mateix model físic i12modes. Independents, sense dependènciaSlurm; no implica
autorització per enviar tot el catàleg118 ni modificar el motor.

Els dos validadors9 comparteixen xarxa, pas600 i12modes.49578282 ha completat:
PF/captura convergits,601mostres,12modes; build0.139s,simulació2.13s,total35.20s,
residualmodal1.37e-9,tancamentestats4.18e-6,màximreal5.30e-12,dens−1.28e-12,
distànciamultiplicadorsdens5.49e-6.
Referència49578325 completada:PF/captura convergits,601mostres,build32.59s,
simulació0.360s,total57.35s,residual2.75e-10,màximreal1.02e-10,
dens1.47e-13,distànciamultiplicadorsdens5.67e-6. L’alternativa redueix
arrencada però al9 és més lenta per simular; no extrapolar al118 encara.
Amb aquest resultat enviat49578581, prova exploratòriaBASE118 del mateix
solver natiu, no catàleg ni canvi de producció. Els validadors usen factory i
accessor de jacobià natius i desen solver_build_s/simulate_s. El pipeline
productiu continua StructuralAD. No donar StructuralCompiled per més ràpid
abans de comparar convergència, residus, periodicitat i dense_check.

49577325 conserva20min perquè Slurm ha rebutjat ampliar-lo en execució.
49578350 substitueix49577832 (cancel·lat mentre pendent) per ampliar també
el límit internCOMPSs. Altres IDs cancel·lats no s’han de rellançar.
Confirmat TIMEOUT de49577325, enviada la repetició118 de2h **49578526**,
mateix solver i model sense pedaços. No és una prova del backend alternatiu.

## Evidència útil i coll d’ampolla

Amb motor remot sense pedaços, dos casos de la BD9 antiga completats:
- 49576618,ID121=generador1:1m35job,55.89sprocessament,12modes,
  PFconvergit,1illa,statusok,caperror,màximreal4.2899e-12.
- 49577243,ID13=línia1:1m42job,67.23sprocessament,12modes,
  PFconvergit,1illa,statusok,caperror,màximreal2.7934e-9.
Aquestes files s’han eliminat amb la regeneració autoritzada de la BD9.

MostresGDB del49577325 a~9–10min confirmen:
_safe_njit ← SparseADJacobian.__init__ ← build_emt_solver ←
EmtSimulationDriver ← run_small_signal_emt_analysis. CompilacióNumba durant
preparació de salut temporal, encara abans dels modes. Worker~96%d’un nucli,
RSS~1.5–2.6GiB. No prova de bloqueig per memòria ni esperaCOMPSs.
El kernel usa nb.jit sense parallel=True: més cores no acceleren aquesta
compilació. COMPSs sí reparteix contingències independents.
El tape compacte natiu no admet heaviside i pot caure al kernel AD generat
gran. StructuralCompiled/warmupOff evita compilar aquell kernel però l’avalua
enPython; pot reduir arrencada i alentir passos. És la prova pendent del9.
Intent d’instal·lar py-spy temporal rebutjat automàticament; no instal·lat.
GDB local ha resolt el diagnòstic, sense canvis al motor.

Problema científic pendent: modes quasi neutres. Validacions base9 anteriors
(amb pedaços)600/1200passos donaven màximrealARPACK1.69e-6/9.00e-6,
mentre operador dens~0; residus1.58e-10/1.80e-9. Evidències a
outputs/validation/ieee9_base/20261201T145416Z_1877205/ i
20261201T145844Z_1930159/. No atribuir-ho a inestabilitat física ni relaxar
arbitràriament el llindar1e-6. Modes seleccionats no certifiquen tot l’espectre.
73tests de l’adaptador i66tests de projecte havien passat abans dels últims
canvis del validador. No atribuir els95tests històrics de pedaços al motor remot.
