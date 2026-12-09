# Correcció de terminals PI: revisió abans de publicar

**Decisió posterior (1/12/2026):** l'usuari ha demanat restaurar el motor
com al remot. Tots els pedaços descrits aquí s'han retirat del checkout i
guardat a stash@{0}. HEAD=origin/master `bac1b901c`. Prova11849576343
cancel·lada abans de la restauració. Aquest document és historial, no una
descripció de pedaços actualment aplicats ni una validació del motor remot.

## Estat actual — 1 de desembre de 2026

La resta del document és l'historial de la investigació; no descriu tota
la configuració actual. Engine actual: `bac1b901c`, amb canvis locals.

- Upstream ha desactivat la crida a `_validate_connections()`. El projecte
  respecta aquest comportament. El helper PI i el mètode local conservats
  no s'executen al constructor: són candidats a retirar per reduir el patch.
  Els seus tests directes no demostren una validació activa en producció.
- La correcció de les definicions duplicades del transformador continua
  present: conserva el factor tap², amb regressions contra el model estàtic.
- El pipeline utilitza explícitament PF equilibrat, sense inventar dades
  de seqüència. El PF3 ja no és un pas del càlcul productiu actual.
- L'equivalent de transformador que conserva G/B és al projecte principal,
  `contingencies/transformer_model.py`, fora del motor.
- IEEE9: contingències ID13 (línia) i ID121 (generador) completades amb PF
  convergit i 12 modes. Això no resol la sensibilitat dels modes quasi neutres
  observada en la comparació del cas base amb l'operador dens.
- IEEE118: prova limitada ID1 enviada (job49576343); encara no hi ha resultat
  modal validat. No publicar el 118 com a resolt.

Preferència explícita de l'usuari: modificar `VeraGrid_TenSyGrid` el mínim
possible. No modificar el motor durant la prova actual ni publicar sense
revisió dels canvis. Les diferències de finals de línia als CSV de `trunk/`
no formen part de les correccions científiques.

## Historial anterior

18 de novembre de 2026. Canvis locals sobre el checkout existent de
`VeraGrid_TenSyGrid`, HEAD `44bae7e8645fa2776db3c5e4132d0454c7195b8b`
(VeraGridEngine 6.7.20). **Sense nou fork, commit ni push.**

## Problema i criteri nou

El validador exigia dos dispositius per fase. Un extrem sense càrrega d'una
línia PI pot tenir una sola connexió externa i, alhora, una capacitat pròpia
que determini la tensió terminal. Amb `q=C*v` i corrent extern nul, KCL dona
`C*dv/dt=±i_serie` segons l'extrem. El signe no afecta la invertibilitat.

Es manté la regla general de dues connexions, amb una excepció acotada:

- La connexió única ha de correspondre a una línia amb model PI natiu.
- El layout de fases de la línia ha de superar la validació existent.
- La C real del mapatge canònic del motor ha de tenir la dimensió correcta,
  valors finits, ser simètrica i positiva definida en les fases actives.
- Els conductors amb neutre explícit continuen amb el criteri anterior.
- Zero connexions, C nul·la/singular/negativa i models personalitzats no
  obtenen aquesta excepció. Es conserven les altres validacions de layout.

El criteri és conservador i específic per a aquest model; no pretén decidir
la validesa de qualsevol dispositiu amb una sola connexió. Tampoc certifica
el rang de tot el DAE, la inicialització ni l'estabilitat modal.

## Què s'ha modificat al motor

1. `src/VeraGridEngine/Simulations/EMT/problems/emt_problem_dae.py`:
   helper `_has_nonsingular_pi_terminal_capacitance` i ús al validador.
   La C s'obté de `static_parameter_mapping_unified.build_line_static_matrices`,
   el mateix mapatge del constructor. El resultat es calcula com a màxim una
   vegada per línia durant la validació. S'actualitza el text de l'error.
2. `src/tests/EMT/test_pi_line_open_terminal.py`: vuit casos de regressió,
   incloent C positiva diagonal/acoblada, C nul·la/singular/negativa, bus
   desconnectat i model personalitzat. Les matrius sintètiques es congelen
   amb `disable_auto_updates` perquè no es regenerin durant el test.
3. `src/tests/EMT/test_emt_system_validation.py`: el cas negatiu de fases
   sense càrrega passa a tenir shunt capacitiu nul a la seva xarxa sintètica.
   Amb capacitat PI positiva ja no representa el defecte que vol comprovar.

No s'han alterat equacions dels templates, paràmetres físics, generadors,
slack, solvers ni toleràncies. No s'ha modificat cap grid de producció.

## Resultats verificats

| Comprovació | Resultat |
| --- | --- |
| Tests de sistema EMT existents + tests nous | **53 passen** |
| Tests del pipeline de contingències | **64 passen** |
| Reproductor mínim: constructor públic | Acceptat, PF i PF3 convergits, slack intacte |
| Validador de connexions sobre el 118 original | Acceptat; SARGENTS ja no es rebutja |
| RAW original respecte del paquet del bug | Idèntic byte a byte |
| EMT complet i modes del 118 | **Pendents**, bloqueig independent al PF3 |

Proves petites a `gp_debug`, un node. Job `49193046`: tests i constructor
mínim; job `49193094`: diagnòstic del validador sobre el 118.
Artefactes a `outputs/validation/emt_terminal_fix_20261118/`:
`pytest.txt`, `minimal.json`, `ieee118_topology.json` i logs.

La primera tanda va detectar un problema del muntatge dels tests: el getter
regenerava les matrius sintètiques des dels paràmetres de seqüència. Es va
corregir el fixture i es va repetir la tanda completa, amb 53 resultats positius.

## Bloqueig independent detectat amb 6.7.20

Abans d'aquesta correcció, la repetició del 118 ja fallava al PF3 amb:

```text
U1 power-flow Z0 must be finite and nonzero for a grounded generator: 4_1.
Check R0/X0; for DGS imports, export r0 and x0 from PowerFactory.
```

No s'han assignat valors artificials a R0/X0 ni canviat connexions per evitar-lo.
El diagnòstic del validador és separat de la construcció completa: confirma
la correcció topològica, però no equival a haver inicialitzat el DAE del 118.

## Canvi auxiliar al projecte de contingències

`validation/emt_topology.py` s'ha adaptat a l'API actual: mapatge unificat
R/L/C/G i registre local d'external mapping al context mínim de diagnòstic.
Això permet provar el validador original sense compilar tot el DAE.
No altera el paquet de reproducció original `bug/` ni les seves evidències.

El filtre anticipat del pipeline productiu encara usa el recompte simple.
S'haurà d'adaptar abans de relançar contingències aprofitant aquesta correcció.
Aquest canvi del pipeline no forma part del patch del motor que es revisa aquí.

## Revisió i publicació

Per revisar el patch, dins `VeraGrid_TenSyGrid`:

```bash
git diff -- src/VeraGridEngine/Simulations/EMT/problems/emt_problem_dae.py
git diff -- src/tests/EMT/test_emt_system_validation.py
git status --short
# El test_pi_line_open_terminal.py és nou: llegir-lo també, encara és untracked.
```

Cal l'aprovació de l'usuari abans de publicar. El nou error PF3 i la validació
modal completa s'han de tractar separadament; no anunciar el 118 com a resolt.


## Diagnòstic del bloqueig PF3 i via en estudi

L'importador `IO/raw/raw_to_veragrid.py` crea generadors sense assignar
R0/X0/R2/X2: queden als defaults 1e-20. Són dades de seqüència no aportades,
no una impedància física mesurada. El nou `generator_sequence_admittance`
requereix Z0 per connexió grounded-star i Z2. Els tests del motor
`test_3ph_pf_positive_sequence.py` també indiquen explícitament que els
fixtures RAW equilibrats no inclouen aquestes dades.

El cas d'estudi és un RAW de seqüència positiva amb contingències d'elements
complets. La via proposada és validar la inicialització EMT directament des
del PF equilibrat, amb `pf_results_3ph=None`. El motor té aquest camí i una
comprovació de compatibilitat de les matrius de línia amb el PF equilibrat.
Aquesta via no canvia la xarxa ni omple impedàncies absents. Si es necessita
estudiar un punt de funcionament desequilibrat, caldran dades de seqüència
justificades o un model que les inclogui.

S'ha enviat una prova exploratòria del cas base 118, job `49193395`,
gp_debug, un node, 30 minuts; artefactes a
`outputs/validation/ieee118_balanced_seed_20261118/`. Consultar-ne el resultat:
encara no s'ha adoptat aquest camí al pipeline productiu ni s'ha afirmat
convergència EMT o modal. No es tracta d'un fallback automàtic després d'un
PF3 fallit: cal establir explícitament quin punt de funcionament s'avalua.


Actualització de la via equilibrada: job `49193395` FAILED, amb PF equilibrat
convergit però error `assembled periodic DAE residual is 99.6` a la inicialització
Auto. Encara no valida EMT del 118. S'ha enviat un diagnòstic d'equacions,
`49193883`, en un node de debug; no s'han canviat toleràncies ni paràmetres.


## Segona correcció local: definicions duplicades del transformador

El diagnòstic del residual 99.6 apunta a les equacions de corrent dels
transformadors, especialment 38_37_1 i 30_17_1.
`Templates/Emt/transformer_emt_template.py` definia tres vegades
`get_series_transformer_emt_template`. La darrera definició, efectiva a Python,
sobreescrivia la primera i ometia el factor tap² dels termes sèrie.

El conveni que comproven els tests existents del motor és:

```text
If = (Vf - tap*Vt) / (tap² * (R + jX))
It = -tap*If
```

La correcció elimina les dues definicions posteriors (203 línies redundants)
i conserva la primera, que ja implementava aquest conveni. No s'han canviat
els taps, impedàncies ni dades dels transformadors. És un quart fitxer del
motor modificat, separat del problema de connectivitat PI.

Job de comparació `49194267`, un node a gp_debug: tests existents contra la
funció original congelada, els mateixos tests amb la correcció, regressions
EMT i nou intent del cas base 118 equilibrat. **Resultats pendents** fins que
s'hagi executat; no afirmar que el residual s'ha resolt encara.


### Resultats de la comparació del tap

Job `49194267`: els tests executats contra la funció original congelada
fallen en **8 casos i passen en 4** (els taps unitaris). Amb la correcció
passen **65 tests**: els 12 del tap i els 53 de regressió EMT/connectivitat.
El job acaba FAILED perquè el pas posterior d'inicialització completa del
118 encara falla, no perquè fallin els tests corregits.

El residual periòdic del 118 baixa de **99.6 a 11.3**, sense canviar dades
ni toleràncies. Per tant, la correcció del tap està verificada contra el
model estàtic, però el 118 encara no té un punt inicial periòdic vàlid.
Artefactes a `outputs/validation/emt_transformer_fix_20261118/`:
`baseline.txt`, `corrected_tests.txt`, `balanced_seed_before_tap_fix.json`
i `balanced_seed_after_tap_fix.json`.

Seguiment diagnòstic del residual restant: job `49194340`, gp_debug, un node.
Resultat pendent a `residuals.json` del mateix directori. No s'ha canviat
cap altre model ni relaxat el criteri d'acceptació.


### Diagnòstic del residual restant: ús incomplet del template a l'adaptador

El job `49194340` confirma que el residual restant 11.3 és màxim a les
equacions de corrent del dispositiu `8_9_1`. Aquesta branca del RAW té
`R=.00244`, `X=.0305`, `B=1.162`. L'importador la classifica com a
transformador per la diferència de tensions nominals dels extrems, i en
conserva la susceptància.

El nostre `attach_emt_models` assigna un template només sèrie a tots els
transformadors i li passa R/X/tap: el seu G/B no queda representat. És una
incompatibilitat de l'adaptador amb el model estàtic, no una nova incidència
del validador del motor. Cal representar el shunt existent i validar el
conveni d'admitàncies abans de repetir el 118. No s'ha canviat B, Vnom ni tap,
ni implementat encara aquest tercer canvi. El cas complet continua pendent.


## Adaptador del projecte: equivalent pi complet

A petició de l'usuari s'ha preparat `contingencies/transformer_model.py`,
separat dels patches del motor. `attach_emt_models` el fa servir per als
transformadors. Reutilitza els ports del template natiu i construeix un
model equilibrat de tres fils amb paràmetres fixos de la xarxa.

Amb `a=tap*vtap_f`, `b=vtap_t`, `Ysh=G+jB` i corrent sèrie intern J:

```text
L*dJ/dt = Vf/a - Vt/b - R*J,       L=X/omega
If = J/a + Ysh*Vf/(2*a²)
It = -J/b + Ysh*Vt/(2*b²)
```

G es representa com a conductància; B positiva amb càrregues/corrents de
condensadors i B negativa amb corrents d'inductors. No es creen nous
dispositius de xarxa: són variables internes del model EMT. Es conserven
R/X/G/B, taps i tensions nominals. La inicialització usa formes d'ona
fonamentals de seqüència positiva. Taps amb angle o grup vectorial desfasat
es rebutgen explícitament; aquest adaptador no és un model de bobinats
trifàsics desequilibrats ni de controls de tap durant la simulació.

73 casos de `validation/test_transformer_model.py` passen al job petit
`49204240` (un node gp_debug): oracle `compute_admittances` del motor,
comparació de corrents i potències als dos terminals i equacions/llavor
periòdiques en quatre fases. Combinacions: taps .9/1/1.1, B -.4/0/1.162,
G 0/.012, 50/60 Hz, taps virtuals unitaris/no unitaris. També es comprova
rebuig de desfasament no suportat i preservació de dades. Els 64 tests
unitaris del pipeline continuen passant.

Reintent del cas base 118 amb aquest adaptador: job `49204335`, un node
`gp_debug`, sortida a `outputs/validation/transformer_pi_20261118/`.
**Encara pendent de revisar la inicialització completa.** El pipeline
productiu continua exigint PF3 i conserva el filtre anticipat; aquesta
prova equilibrada és independent i encara no canvia el mode de producció.


### Primer resultat del 118 amb l'adaptador pi

El job `49204335` ha arribat al validador periòdic original, que retorna
**RESOLVED: Periodic steady state verified at four phases without EMT time
integration**. L'observador no troba equacions amb residual superior a 1e-5.
Això supera els residus anteriors 99.6 i 11.3 amb les mateixes dades de xarxa.

El constructor continua després amb les derivades inicials/compilació; a
l'última consulta encara RUNNING (~11 minuts). El `result.json` final no ha
retornat: no s'ha comprovat encara el residual numèric final del report,
logger ni integració temporal ni modes. La comprovació anterior no és una
validació completa del cas. Consultar el job abans del següent pas.


### Resultat final del constructor 118

Job `49204335` COMPLETED, exit0 (16min05s). El constructor retorna sense
errors de logger, amb **2900 estats**, inicialització **RESOLVED** i residual
final **1.3244072505358417e-10**. Slack, seqüències i RAW es mantenen intactes.
Això substitueix els estats pendents descrits abans: la construcció i la
comprovació periòdica de quatre fases han passat. Encara no és una prova
completa de trajectòria ni d'estabilitat modal.

Nou job de validació `49205372`, gp_debug, un node, 120min: captura d'un
període amb 600 passos i 12 modes. Selecció equilibrada explícita via
`./validation/run_base_case.sh 118`; no modifica el pipeline productiu.
Resultats pendents a
`outputs/validation/ieee118_base_case/modal_balanced_20261118/`.
