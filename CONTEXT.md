# Context del projecte

Actualitzat el 7 de desembre de 2026. Llegir abans de treballar.
Revalidar Git, Slurm i BD: els estats següents són una fotografia.
Les instruccions actuals de l’usuari prevalen. Actualitzar les seccions,
no acumular un diari cronològic.

## Objectiu i decisions vigents

Consolidar el càlcul EMT/modal amb IEEE9, obtenir resultats IEEE118 i després
escriure un paper conjunt power systems/HPC. El 118 és el cas principal del
paper; el 9 serveix per depurar i validar. El cas base i tres contingències
N−1 del 118 tenen referències numèriques. Encara no hi ha escalabilitat multinode demostrada.

- Català, eficiència i autonomia; pocs fitxers i experiments justificats.
  Prioritzar casos per ID de les BD originals, sense còpies innecessàries.
- Només desactivar elements de contingència. No canviar slack, setpoints,
  R/X/G/B, taps, Vnom, connexions, ni inventar impedàncies de seqüència
  o afegir dispositius físics per fer convergir el model.
- PF observat no convergit i múltiples illes són risc. Excepcions sense
  PF mesurat i modes no resolts són desconegut, no inestabilitat demostrada.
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
--grid/--db seleccionen xarxa/BD; --reset-db força esborrat.
--ids, --pending, --all NO regeneren; --skip-risk omet informes.
config.py encara9 i CLEAR_DB_ON_START=True: no executar sense flags per
reprendre resultats. --batch-size256 és mida de transacció, no concurrència.
Només el mestre accedeix a SQLite; workers calculen.

## Resultats de Slurm i punt de represa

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

49834009 compara la inicialització de l'ID 202 i la xarxa base del 118,
mateix motor i configuració, un node a `gp_debug`. Enllaça les equacions
de Kirchhoff amb el bus i els corrents amb els terminals mitjançant
identificadors simbòlics. Consulta la BD en mode readonly i s'atura abans
d'integrar o calcular modes. Revisar els registres `ROW`, `INIT`,
`ADDITIONAL_CHECK` i `CHECKED` a
`outputs/validation/ieee118_kcl_L2x9hg4f/slurm-49834009.out`. Si la via Auto
del control és diferent, el log separa la seva comprovació periòdica
addicional del resultat de la inicialització nativa.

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

## BSC i següent pas

Proves petites a gp_debug,1node,màxim120min. L’usuari prefereix marge:
validador ja demana2h. Pipelines completes autoritzades a gp_bsccs;
9actual8h. Màxim conegutgeneral2880min. QOSMaxJobsPerUserLimit impedeix
simultanisdebug: els validadors esperen el118. No hi ha salloc ni monitor.
COMPSs3.4.post2609, hdf5+Python3.12.1 abans de .venv; unsetPYTHONHOME/PYTHONPATH.
local_disk per master/worker; BD i informes persistents al compartit.
Sense --mem (2GB/CPU per defecte); threadsOMP/MKL/OPENBLAS/NUMEXPR1.
COMPUTING_UNITS1 reserva un core per tasca. No afegir --wall_clock_limit:
enqueue_compss el deriva d’EXEC_TIME. Ampliar només Slurm no amplia COMPSs.

1. Revalidar els jobs de la taula, llegir logs i BD/informes; no duplicar pipeline9.
2. Comparar els dos solvers al9 amb criteris numèrics, no només exitcode/temps.
3. Al 118, revisar alternatives a l'Arnoldi actual i com validar els modes
   obtinguts. Els perfils ja separen la construcció de l'operador i ARPACK.
4. Paper després de validar. No copiar benchmark118~87.6s de trunk: utilitza
   un altre model/dades i omple seqüències absents. No aplicable al nostreRAW.
   ML=multilineal: pipeline actualNOusaML. La conversió globalEMT del missatge
   extern no és al checkout; l’usuari no pot aportar commit/diff, no insistir.
