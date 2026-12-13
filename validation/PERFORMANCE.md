# Protocol de rendiment: IEEE 118

**Estat a 10 de desembre de 2026.** El cas base del 118 té una referència densa
i un contrast temporal no lineal del mode dominant. Tres contingències N−1
tenen una referència densa amb tangent consistent i un contrast amb ARPACK.
L'N−2 28647 també té una comparació amb el mateix operador per als dos
solvers. El pilot multinode de 16 casos ha acabat a un i dos nodes.
El 9 és una comprovació de suport del flux complet i la cobertura.

## Model estudiat

S'utilitza el RAW del 118 amb els templates EMT de VeraGrid del pipeline.
`stability_analysis` és un altre estudi: no n'incorporem models ni paràmetres.
La ruta del RAW dins aquell submòdul només identifica el fitxer estàtic utilitzat.

## Reproducibility record

The [workflow repository](https://github.com/CITCEA-UPC/probabilistic_contingencies)
and both submodules are public. The checked-in submodule URLs use GitHub SSH.
See the [setup instructions](../README.md#setup) for the Python environment.
The generated databases, reports and Slurm logs reside under `outputs/`.

- **Network snapshot.** `stability_analysis/stability_analysis/data/raw/IEEE118busNREL.raw`,
  PSS/E RAW v34, 50 Hz. SHA-256
  `5d0f3d1ccbb641e7c7f75fb71eb7f9ce42d5d50bb658137e4449fb03e84c0882`.
  The file is tracked at this path within the `stability_analysis` submodule
  at revision `49c9064768584149f93118eee6ef2471bef1e237`.
- **Software.** The 118-bus production configuration and the repeated 32-case
  benchmark used VeraGrid TenSyGrid revision
  `11ce9bd95cd2e5b878d0a944ed7567dcfa25becd`. The earlier 14-case concurrency
  pilot used `bac1b901cf2e93405480d45928c8098c45c86696`. The repeated benchmark
  used BSC modules `COMPSs/3.4.post2609` and `python/3.12.1`.
- **Balanced power flow.** The workflow uses VeraGrid's default
  `PowerFlowOptions` at the recorded engine revision. The initial method is
  Newton–Raphson with retry enabled, a residual tolerance of `1e-6` and a
  25-iteration setting. Reactive-limit control and distributed slack are
  disabled. The balanced solution initializes the EMT model.
- **Dynamic templates.** [The model assembly](../contingencies/contingency.py)
  uses a Sauer–Pai synchronous machine with the governor, exciter and power
  system stabilizer from `get_complete_generator_template_emt`. The
  [pinned template source](../VeraGrid_TenSyGrid/src/VeraGridEngine/Templates/Emt/generator_emt_type_template.py)
  defines the machine and controller parameters. Lines use a three-phase
  π-equivalent without a neutral or added numerical damping conductance.
  Two-winding transformers use the [project π adapter](../contingencies/transformer_model.py),
  including the imported series and shunt parameters and real and virtual
  taps. Loads use a floating-star equivalent with resistance and an
  inductive branch when reactive demand is nonzero.
- **One-mode path.** [The implementation](../contingencies/dominant_mode.py)
  uses the structural compiled solver with warmup disabled, trapezoidal DAE
  integration, automatic initialization and an integration tolerance of
  `1e-6`. It captures one period at 600 time steps and builds a consistent
  DAE tangent. ARPACK requests the largest-magnitude multiplier with
  `k=1`, a Krylov dimension of up to 30 and tolerance `1e-8`. Acceptance
  requires scaled state closure ≤ `1e-4` and relative eigenpair residual
  ≤ `1e-8`. The growing-mode threshold is Re(λ) > `1e-6 s⁻¹`.
- **Standard modal path.** The 9-bus workflow check used the structural
  automatic-differentiation solver with trapezoidal DAE integration and
  tolerance `1e-6`. A 20 ms EMT health check at 1 µs per step precedes a
  separate one-period capture at 600 steps. The modal solver requests 12
  modes with a Krylov dimension of 30.

The per-run `VERAGRID_EMT_INIT_CACHE_DIR` starts empty and is shared by the
workers of that run. It stores reduced EMT initialization solutions and
state right-hand-side vectors. Repetitions use separate directories.

## Condicions abans de començar

1. Preservar les dades físiques i la configuració operativa. El flux actual
   usa PF equilibrat i conserva el recompte de connexions només com a
   diagnòstic. El rebuig antic de SARGENTS pertany a les files històriques.
2. La comparació del pilot modal documentada a continuació valida l'opció
   de cribratge amb un mode dominant. El flux PyCOMPSs per defecte manté
   StructuralAD i 12 modes.
3. Si s'adopta una configuració nova al pipeline, comprovar primer que
   manté els resultats i els diagnòstics en un subset amb casos modals i
   casos amb retorn anticipat. Fixar els IDs abans de comparar recursos.

No enviar benchmarks abans de superar aquestes condicions. No executar
automàticament tota la matriu d'experiments.

## Comparació modal

Totes les execucions de la taula fan servir 600 passos per període,
StructuralCompiled amb warmup desactivat i tangent consistent del DAE.
Cada càrrega correspon a un únic cas del catàleg IEEE 118.

| ID | Element desconnectat | Job dens | Re(λ) dominant dens (s⁻¹) | Residu relatiu màxim dens | Job ARPACK k=1 |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | Línia índex 0 | 49771689 | +32,07735 | 3,99·10⁻⁹ | 49828447 |
| 176 | Generador índex 0 | 49771718 | +30,90296 | 8,09·10⁻¹⁰ | 49828448 |
| 229 | Transformador índex 0 | 49771720 | +32,06635 | 7,62·10⁻¹⁰ | 49828449 |

Per a cada parella, recuperar els valors sense arrodonir del JSON o del log.
Comparar el dominant complex i la seva part real, el residu del dominant,
el tancament del cicle i la dimensió projectada. L'objectiu preliminar és un
residu relatiu ≤ 10⁻⁸. Les referències denses resolen l'espectre complet i el
validador en comprova els 12 seleccionats. Les proves iteratives busquen
només el dominant. Cal distingir el cost de recuperar el mateix dominant
del cost de resoldre tot l'espectre.

Recollir el nombre d'aplicacions i el temps d'ARPACK, la construcció de
l'operador, la construcció densa i diagonalització quan pertoqui, i el temps
Slurm. Separar aquestes fases quan es compari el cost. Els tres casos són
una comprovació de viabilitat amb una repetició per mètode i cas. La selecció
del primer element de cada tipus encara no permet estimar la cobertura del
catàleg ni afirmar un speedup general. Les rutes dels logs són a CONTEXT.md.

## Workload comparable

- Catàleg complet: 239 N−1 i 28.441 N−2 úniques, 28.680 casos sense cas base.
- Fer primer un pilot fix més petit per estimar temps, memòria i proporció de
  casos modals. Escollir la mida del workload final amb aquestes mesures;
  no assumir que el catàleg complet cap al walltime.
- Mateixos IDs, ordre, models, toleràncies i versió del motor a totes les
  configuracions comparades. Un subset fix és vàlid per comparar recursos;
  no s'han de barrejar subsets diferents en una corba de strong scaling.
- Cada repetició treballa sobre una **còpia independent** de la mateixa BD.
  Passar la llista fixa amb `--ids` perquè es recalculi la mateixa càrrega.
- No regenerar el catàleg amb el `config.py` actual: selecciona el 9 per defecte.
- Separar dos workloads si cal: conjunt representatiu del pipeline complet
  i subset de casos que realment arriben a modal. Identificar com s'ha escollit
  el subset; no extrapolar-ne la cobertura al conjunt complet.
- Retenir els casos fallits i els errors en els recomptes. No eliminar una
  repetició lenta o fallida per obtenir una corba millor.

## Matriu progressiva

| Fase | Nodes | Canvi controlat | Repeticions previstes | Decisió |
| --- | --- | --- | --- | --- |
| Prova funcional | 1, `gp_debug` | Un cas per prova | Una inicial; repetir si canvia el codi | Corregir qualsevol error abans d'escalar |
| Pilot de cost | 1, general | Subset fix i petit | 3 | Estimar cost i memòria abans del catàleg |
| Recursos per tasca | 1, general | CU 8, 4, 2, 1; resta fixa | 3 per configuració viable | Fixar CU segons temps, memòria i cost |
| Strong scaling | 1, 2, 4, general | Només nombre de nodes | 3 per configuració | Ampliar a 8 només si hi ha prou feina i guany |
| Persistència | Nombre fix de nodes | Lots de 64, 256, 1024 | 3 per configuració viable | Comparar temps i memòria amb mateix resultat |
| Diagnòstic runtime | Configuració representativa | Tracing activat/desactivat | Parella comparable; ampliar si cal | Interpretar ocupació i sobrecost |

CU són recursos reservats, no fils de càlcul demostrats. CU=8 és un punt
inicial conservador per limitar concurrència, no l'òptim establert. No arribar
a CU=1 si el pilot indica manca de memòria. Mantenir `NATIVE_THREADS=1` en
aquesta primera matriu per no canviar dues variables alhora.

Strong scaling: mateix `CPUS_PER_NODE=112`, `WORKER_IN_MASTER_CPUS=112`, CU,
batch, workload i paràmetres numèrics. El mestre també pot executar workers;
declarar aquesta configuració i la càrrega del mestre en interpretar eficiència.
La cua general s'utilitza per a les comparacions multinode. Les proves que
enviï l'assistent han de continuar sent petites, d'un node a debug.

Amb 3 repeticions, mostrar mediana i mínim/màxim; no presentar-ho com un
interval de confiança. Alternar l'ordre de configuracions quan sigui viable
per reduir el biaix temporal del sistema compartit. Si la variabilitat impedeix
distingir configuracions, fer repeticions addicionals abans de concloure.

## Pilot de distribució en un i dos nodes

Càrrega fixa de 16 N−1 amb PF convergit i mode creixent verificat al RAW
original de 50 Hz. La selecció cobreix línies, generadors i transformadors
i reutilitza com a referència els dos pilots modals. És una prova de
distribució amb càrrega modal, amb 16 casos coneguts i cap estimació de la
taxa global d'inestabilitat.

```text
1,44,59,87,117,131,189,194,203,212,216,231,232,234,235,236
```

Per a la parella inicial, demanar 16 CPU per node, 16 slots de worker al
master, CU=4 i `NATIVE_THREADS=1`. Això permet fins a 4 i 8 tasques
simultànies, respectivament. Variar només `NUM_NODES=1/2` a la cua general.
Fer còpies SQLite independents de la BD de represa i usar els mateixos
`--ids`, `--pilot-dominant --skip-risk --batch-size 1` i el mateix commit
del motor als dos jobs. Cada repetició ha de partir d'una memòria cau
freda i equivalent. Executar des de directoris separats i comprovar als
logs la ubicació de la memòria cau i el repartiment efectiu de tasques.

Comprovar els 16 resultats desats en cada execució i comparar
diagnòstic, exponent i residu cas a cas. Els exponents han de superar les
mateixes comprovacions de tancament (≤1e-4) i residu (≤1e-8) que al pilot.
Guardar temps de processament i temps Slurm per separat. Els 16 casos
poden servir per detectar sobrecost de distribució, però només donen
dues tandes teòriques en dos nodes. Per mesurar strong scaling amb
repeticions, ampliar la càrrega fixa amb els casos modals que confirmi
la passada N−1 i tornar a mesurar la base d'un node amb aquella càrrega.

| Nodes | Job | Casos desats | Processament (s) | Slurm (s) | Node-hores | Mediana per cas (s) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 49842064 | 16 | 913,24 | 1.237 | 0,344 | 220,56 |
| 2 | 49842065 | 16 | 475,06 | 547 | 0,304 | 229,31 |

Les node-hores es calculen amb els nodes assignats i el temps Slurm.
El pilot dona una acceleració de processament d'1,92× i una eficiència
del 96,1% a dos nodes. El residu relatiu màxim és 6,66·10⁻¹⁰ i la
diferència màxima entre exponents és 2,83·10⁻¹⁰ s⁻¹. La mesura de node-hores
i la variabilitat queden pendents de contrast amb més repeticions.

Des de l'arrel del repositori, aquesta comanda prepara dues còpies de
la mateixa instantània i envia els dos jobs de comparació a la cua
general. Es pot executar independentment del N−1 de producció.

```bash
(
    set -e
    checkpoint="$PWD/outputs/validation/ieee118_n1_checkpoint_Luh6Tx3I/results.db"
    ids=1,44,59,87,117,131,189,194,203,212,216,231,232,234,235,236
    pilot_dir=$(mktemp -d "$PWD/outputs/validation/ieee118_multinode_XXXXXXXX")
    mkdir "$pilot_dir/1node" "$pilot_dir/2node"

    python3 - "$checkpoint" "$pilot_dir" "$ids" <<'PYCODE'
import sqlite3
import sys
from pathlib import Path

source, directory = (Path(arg).resolve() for arg in sys.argv[1:3])
ids = tuple(map(int, sys.argv[3].split(",")))
first = directory / "1node" / "results.db"
second = directory / "2node" / "results.db"
with sqlite3.connect(source.as_uri() + "?mode=ro", uri=True) as db, sqlite3.connect(first) as copy:
    db.backup(copy)
    parameters = ",".join("?" for _ in ids)
    count = copy.execute(
        f"SELECT COUNT(*) FROM contingency_results WHERE contingency_id IN ({parameters}) "
        "AND level=1 AND status='ok' AND stable=0 AND eigenvalues IS NOT NULL", ids
    ).fetchone()[0]
    if count != len(ids):
        raise SystemExit("El checkpoint no conté els 16 casos modals de referència.")
    with sqlite3.connect(second) as other:
        copy.backup(other)
PYCODE

    for nodes in 1 2; do
        run_dir="$pilot_dir/${nodes}node"
        QOS=gp_bsccs EXEC_TIME=120 NUM_NODES="$nodes" \
        CPUS_PER_NODE=16 WORKER_IN_MASTER_CPUS=16 COMPUTING_UNITS=4 \
        NATIVE_THREADS=1 TRACING= LOG_DIR="$run_dir" \
        VERAGRID_EMT_INIT_CACHE_DIR="$run_dir/emt_init_cache" \
        JOB_NAME="ieee118_${nodes}node_pilot" \
            ./pycompss_mn.sh --db "$run_dir/results.db" --ids "$ids" \
            --pilot-dominant --skip-risk --batch-size 1
    done
    printf 'Directori del pilot: %s\n' "$pilot_dir"
)
```

El temps del pilot s'obté dels jobs sense tracing. La distribució es pot
confirmar amb els logs dels workers o amb una execució diagnòstica amb
tracing, que queda fora de la comparació de temps.

Quan tots dos jobs acabin, posar els IDs de Slurm corresponents i el
directori que ha imprès el llançament. El resum compara només els casos
confirmats pels logs i en mostra diagnòstic, distància modal i mètriques
disponibles. Fer servir `sacct` per obtenir el temps total del job.

```bash
python3 -m validation.benchmark_report \
  --ids 1,44,59,87,117,131,189,194,203,212,216,231,232,234,235,236 \
  --run "$PILOT_DIR/1node/results.db" "$PILOT_DIR/1node/compss-$JOB_1.out" \
  --run "$PILOT_DIR/2node/results.db" "$PILOT_DIR/2node/compss-$JOB_2.out"
sacct -X -j "$JOB_1,$JOB_2" -o JobID,State,Elapsed,NNodes,AllocCPUS,ExitCode
```



## Comparació repetida amb una càrrega més gran

El lot de 32 N−1 amb mode creixent verificat conserva els 16 del pilot.
Afegeix set línies i cinc generadors triats al punt central de cada
estrat d'ID ordenat, i els quatre transformadors restants amb mode
creixent. Amb quatre i vuit tasques simultànies, el lot dona
aproximadament vuit i quatre tandes, respectivament.

```text
1,14,38,44,59,63,86,87,111,117,131,139,162,180,189,191,194,201,203,212,213,216,224,229,230,231,232,233,234,235,236,237
```

Executar tres repeticions a un node i tres a dos nodes. Alternar
l'ordre d'enviament entre parelles i conservar una còpia i una memòria
cau freda independent per execució. Mantenir les opcions del pilot de
16 casos, inclosos 16 CPU per node, CU=4, un fil natiu, lot de persistència
d'un cas i tracing desactivat. Refer la base d'un node amb la nova llista.
Consultar les sis execucions des de l'arrel del repositori:

```bash
python3 -m validation.benchmark_report --manifest outputs/validation/ieee118_b32_1pzZ9ds5/jobs.tsv
```

El resum llegeix `ids.txt`, el manifest, els logs i les BD, i consulta
`sacct` per obtenir l'estat i el temps de paret. Cada execució acceptada
ha d'haver desat els 32 casos amb un mode creixent cadascun, amb residu
≤ 10⁻⁸ i tancament ≤ 10⁻⁴. Els diagnòstics i motius han de coincidir
amb la primera execució acceptada i els exponents han de concordar dins
d'1·10⁻⁶ s⁻¹ en valor absolut. El resum conserva l'estat de totes les
execucions i dona medianes, mínims i màxims dels temps de processament,
temps Slurm i node-hores. Publica el speedup i l'eficiència quan totes
les execucions del manifest passen la validació.

Resultats del 9/12/2026, tres execucions completes per configuració:

| Nodes | Processament mediana [mín., màx.] (s) | Slurm mediana [mín., màx.] (s) | Node-hores mediana |
| ---: | ---: | ---: | ---: |
| 1 | 1.758,94 [1.757,78, 1.762,53] | 1.798 [1.798, 1.809] | 0,4994 |
| 2 | 898,62 [897,13, 914,64] | 944 [933, 953] | 0,5244 |

Acceleració de processament 1,96× i eficiència del 97,9%. Els 32
diagnòstics concorden en totes les execucions. Diferència màxima
entre qualsevol parell de repeticions 3,00·10⁻¹⁰ s⁻¹, residu modal
màxim 6,66·10⁻¹⁰ i error màxim de tancament 1,89·10⁻⁵.

The fixed set consists of **13 line, 10 generator and nine transformer**
outages. Slurm's allocation and the worker slots have different meanings
in these runs:

| Slurm jobs | Nodes | Allocated logical CPUs | Configured worker slots | Maximum concurrent tasks | Elapsed time in job order (s) |
| --- | ---: | ---: | ---: | ---: | --- |
| 49880039, 49880042, 49880043 | 1 | 224 | 16 | 4 | 1,809; 1,798; 1,798 |
| 49880040, 49880041, 49880044 | 2 | 448 | 32 | 8 | 944; 953; 933 |

Both configurations used four computing units per task and set native
numerical-library thread counts to one. The ratios of the median times are
1.96× for processing and 1.90× for Slurm elapsed time. The median cost
increases from 0.4994 to 0.5244 node-hours. The complementary equal-concurrency control used the same 32 cases and
eight simultaneous tasks, with 32 worker slots on one node or 16 per node
on two nodes and four computing units per task. The single runs took 953
and 943 s of Slurm elapsed time (909.51 and 893.97 s of master processing),
with matching diagnoses and modes. This gives an observed elapsed-time
speedup of 1.01. The jobs and logs are listed under
outputs/validation/ieee118_equal_concurrency_rY4DvG5i/.

To reproduce one repetition, put the 32 IDs above on a single line in
`ids.txt`. Use a completed catalogue of the original 118-bus snapshot as
`source_db`, with its writer stopped. Repeat with a fresh directory for
each node count and repetition.

```bash
mkdir -p "$PWD/outputs/validation"
nodes=1                            # use 2 for the other configuration
source_db="$PWD/outputs/databases/results_IEEE118busNREL.db"
run=$(mktemp -d "$PWD/outputs/validation/ieee118_b32_XXXXXXXX")
cp "$source_db" "$run/results.db"
ids=$(cat ids.txt)

QOS=gp_bsccs EXEC_TIME=120 NUM_NODES="$nodes" \
CPUS_PER_NODE=16 WORKER_IN_MASTER_CPUS=16 COMPUTING_UNITS=4 \
NATIVE_THREADS=1 TRACING= LOG_DIR="$run" \
VERAGRID_EMT_INIT_CACHE_DIR="$run/emt_init_cache" \
./pycompss_mn.sh --db "$run/results.db" --ids "$ids" \
  --pilot-dominant --skip-risk --batch-size 1
```

## Reproduce the complete 118-bus benchmark

From the repository root on MareNostrum 5, use the following command once
for each node count (1, 2, 4, 8 and 16), with the BSC project account
assigned to the user. Each run starts with a fresh catalogue and EMT cache.

```bash
nodes=16
project=bsc15
grid="$PWD/stability_analysis/stability_analysis/data/raw/IEEE118busNREL.raw"
mkdir -p "$PWD/outputs/validation"
run=$(mktemp -d "$PWD/outputs/validation/ieee118_e2e_${nodes}n_XXXXXXXX")
printf '%s  %s\n' \
  5d0f3d1ccbb641e7c7f75fb71eb7f9ce42d5d50bb658137e4449fb03e84c0882 "$grid" |
  sha256sum --check
PROJECT="$project" QOS=gp_bsccs EXEC_TIME=720 NUM_NODES="$nodes" \
CPUS_PER_NODE=16 WORKER_IN_MASTER_CPUS=16 COMPUTING_UNITS=4 \
NATIVE_THREADS=1 PYTHON_MODULE=3.12.1 COMPSs_VERSION=3.4.post2609 \
LOG_DIR="$run" VERAGRID_EMT_INIT_CACHE_DIR="$run/emt_init_cache" \
MPLBACKEND=Agg MPLCONFIGDIR="$run/matplotlib" TRACING= \
./pycompss_mn.sh --grid "$grid" --db "$run/results.db" \
  --risk-out "$run/risk_analysis" \
  --static-census-out "$run/risk_analysis/static_census" \
  --n2-conditioned --pilot-dominant --batch-size 1
```

Record Slurm elapsed seconds for the whole job, `processing_total_s` from
`PROCESS_PERFORMANCE` in the job output and `seconds` from
`risk_analysis/static_census/summary.json`. Check agreement in all
28,680 production diagnoses and in the static case outcomes across node counts.
The reported timing series predates the addition of the frequency–impact
SVG to the final reporting stage.

The separate modal audit uses the intersection of production N−2 cases
with reason `n2_inherited_modal_instability` in
`risk_analysis/IEEE118busNREL_scenarios.csv` and case IDs with status
`pf_within_checked_limits` in `risk_analysis/static_census/cases.csv`.
Extract the case IDs from `source_ids` in the scenarios file and
`contingency_id` in the census. The intersection contains 766 IDs. The
reported audit used a 24-case pilot and two batches of 371. Give each
batch a separate copy of the completed production database and a fresh
cache, and pass the batch's comma-separated IDs using
`--db <copy> --ids <ids> --pilot-dominant --skip-risk --batch-size 1`.
Compare the growth rates, eigenpair residuals and scaled closure errors
with the one-mode settings above.

## Límit inferior del temps del pipeline complet

Amb els temps mesurats a la passada de 16 nodes 50011116 del benchmark complet, suposem
durades de tasca fixes i concurrència il·limitada en la fase PyCOMPSs.
El mestre executa l'informe i el cens en sèrie després de tancar els
resultats i la criba. La durada del job en aquest model és com a mínim
la suma d'aquests termes:

| Terme | Font | Segons |
| --- | --- | ---: |
| Tasca N−1 més llarga, cas 29 | Màxim d'\`execution_time\` dels 239 N−1 a la BD | 242,32 |
| Informe de risc | \`risk_reports_s\` del log del mestre | 6,04 |
| Cens estàtic en sèrie | \`seconds\` del resum del cens | 2308,54 |
| **Límit inferior parcial** | **Suma de les tres fases** | **2556,90** |

Equival a 42,62 min. La BD, el log i el resum del cens són al subdirectori
`node_16` del manifest `outputs/validation/ieee118_e2e_XCSraRF4/jobs.tsv`. L'arrencada i el tancament del runtime, la creació
del catàleg, la criba i persistència dels N−2, l'avaluació base del
cens i els gràfics dels rànquings se sumen a aquests termes. El límit
descriu la implementació i les durades mesurades al job de referència.
Paral·lelitzar el cens o canviar la durada de les tasques canviaria el
límit.

## Temps i mètriques

| Mètrica | Font / definició | Disponibilitat actual |
| --- | --- | --- |
| Temps del job | `sacct`: `Elapsed`, estat i codi de sortida | Inclou arrencada i tancament; no és temps pur del càlcul |
| Espera de cua | Diferència entre inici i enviament | Separar del temps d'execució |
| Cost per contingència | Columna `execution_time` de la BD | Cost intern del worker; no inclou espera de scheduling ni transport |
| Distribució de costos | Mediana, p90, p99, màxim; agrupats per estat/modal | Derivable de les BD; no hi ha encara resum automàtic de benchmark |
| Temps de processament al mestre | `PROCESS_PERFORMANCE.processing_total_s`: càrrega fins a final del processament, incloent alliberament de futures i logs | Implementat; exclou preprocess, selecció d’IDs, informes i arrencada/tancament de COMPSs |
| Temps de persistència | `persist_results_s`: crida completa a `storage.save_results` | Implementat; inclou validació/serialització, obertura SQLite i transacció, no només motor SQL |
| Temps d’espera | `wait_results_s`: crides a `compss_wait_on` | Implementat; inclou sincronització i recepció, no és temps pur de CPU |
| Temps d’informes | `RISK_PERFORMANCE.risk_reports_s`: crida a `run_analysis` | Implementat; exclou l’import inicial del mòdul |
| Throughput | Casos persistits / temps d'execució definit | Declarar quin denominador s'utilitza |
| Cobertura científica | Casos amb diagnòstic i casos amb modes vàlids, per estat | Derivable de resultats; `calculated=1` no implica diagnòstic resolt |
| Node-hores | Nodes assignats × hores de job | Inclou recursos reservats encara que estiguin ociosos |
| Memòria | `sacct` per passos/processos i mètriques disponibles del runtime | `MaxRSS` no s'ha de presentar com suma de memòria de tots els workers |
| Ocupació i esperes | Traces PyCOMPSs | Només disponible si s'activa tracing |

Els temporitzadors mínims del mestre ja estan implementats amb `perf_counter`.
Les línies `PROCESS_PERFORMANCE {JSON}` i `RISK_PERFORMANCE {JSON}` queden
als logs. No confondre el temps que triga `enqueue_compss` a enviar el job
amb el temps del job. No sumar durades concurrents per estimar temps de paret.

En els set N−1 confirmats del job 49836373, la mediana de construcció
de l'operador projectat és 120,62 s i la d'ARPACK és 9,04 s. La construcció
representa una mediana del 39,2% de la suma de les fases instrumentades
per cas. La fase que construeix i inicialitza el problema costa 125,59 s
en mediana en el mateix lot.
La fase crida l'avaluador del jacobià i factoritza una matriu dispersa
per cadascun dels 600 passos. El job 49837345 separa aquestes crides en
l'ID 1: avaluació del jacobià 117,44 s (96,8%), factorització LU 3,84 s
i temps total de construcció de l'operador 121,33 s. Retorna l'exponent
+32,0773457603 s⁻¹ amb residu 6,61e-11. És una mesura d'un sol cas.

Calcular `S(n)=T(1)/T(n)` i `E(n)=S(n)/n` per un mateix abast de temps i el
mateix workload. Un node COMPSs és la base de strong scaling, no execució
seqüencial: pot tenir molts workers simultanis. Una execució local en sèrie
és una comparació diferent i només s'ha d'afegir si és viable i comparable.

`--skip-risk` separa el cost del càlcul i persistència del postprocessat.
Mesurar els informes de risc per separat i incloure'ls quan es presenti el
temps de tot el pipeline. Si es publica només `Elapsed` del job amb skip-risk,
anomenar-lo temps del job de càlcul, no temps complet amb informes.

## Plantilla manual d'una execució (NO executar encara)

Exemple de configuració; **no és una recomanació final de recursos**. Enviar
des de l'arrel quan el pilot i la validació ho justifiquin:

```bash
mkdir -p "$PWD/outputs/validation/ieee118_performance"
RUN_DIR="$(mktemp -d "$PWD/outputs/validation/ieee118_performance/run_XXXXXX")"

# Còpia coherent de SQLite. L'original s'obre en mode només lectura.
python - "$PWD/outputs/databases/results_IEEE118busNREL.db" "$RUN_DIR/input.db" <<'PY'
import sqlite3
import sys
from pathlib import Path
source = sqlite3.connect(Path(sys.argv[1]).resolve().as_uri() + '?mode=ro', uri=True)
target = sqlite3.connect(sys.argv[2])
try:
    source.backup(target)
finally:
    target.close()
    source.close()
PY

QOS=gp_bsccs EXEC_TIME=2880 NUM_NODES=1 \
CPUS_PER_NODE=112 WORKER_IN_MASTER_CPUS=112 \
COMPUTING_UNITS=8 NATIVE_THREADS=1 \
LOG_DIR="$RUN_DIR/logs" \
./pycompss_mn.sh --db "$RUN_DIR/input.db" --all --batch-size 256 --skip-risk
```

`--all` aquí calcula el catàleg complet de la còpia. Per un pilot, preparar
una selecció fixa amb `--ids` i mantenir-la a totes les repeticions del pilot.
No aplicar aquesta plantilla sobre la BD original. La comanda de còpia pot
executar-se en login; els càlculs van als nodes via el launcher.

## Represa del pilot modal només per a N−1

Per avançar el catàleg d'aplicació, usar una BD de treball i seleccionar
només els N−1 que hi queden pendents. Abans d'enviar el lot, incorporar-hi
els casos confirmats de qualsevol pilot encara en curs per evitar duplicar
càlculs. Aquesta represa és independent de les repeticions de rendiment.

```bash
CHECKPOINT_DB="$PWD/outputs/validation/ieee118_n1_checkpoint_Luh6Tx3I/results.db"
IDS="$(python3 - "$CHECKPOINT_DB" <<'PY'
from pathlib import Path
import sqlite3
import sys

uri = Path(sys.argv[1]).resolve().as_uri() + '?mode=ro'
with sqlite3.connect(uri, uri=True) as db:
    rows = db.execute("SELECT contingency_id FROM contingency_results "
                      "WHERE level=1 AND status='pending' ORDER BY contingency_id")
    print(",".join(str(cid) for (cid,) in rows))
PY
)"
if [ -n "$IDS" ]; then
    LOG_DIR="$(mktemp -d "$(dirname -- "$CHECKPOINT_DB")/n1_XXXXXXXX")"
    QOS=gp_bsccs EXEC_TIME=2880 NUM_NODES=1 CPUS_PER_NODE=8 \
      WORKER_IN_MASTER_CPUS=8 COMPUTING_UNITS=4 NATIVE_THREADS=1 \
      LOG_DIR="$LOG_DIR" ./pycompss_mn.sh --db "$CHECKPOINT_DB" --ids "$IDS" \
      --pilot-dominant --skip-risk --batch-size 1
fi
```

La selecció exclou els N−2. Un mode creixent verificat tanca la classificació
de fallada del N−1. `modal_dominant_unresolved` identifica els casos on cal una
segona passada modal. Les excepcions de preparació o d'EMT requereixen
diagnòstic abans de decidir si val la pena repetir. Quan estigui tancada la
classificació N−1, `--pending --n2-conditioned` aplica el filtre als N−2.

## Registre mínim i criteris per avançar

Per repetició guardar la comanda exacta, job ID, commits del projecte/motor,
hash del RAW, IDs del workload i resultats. BD independent i logs de cada run
es conserven sota `outputs/validation/ieee118_performance/`, fora de Git.
No cal afegir un sistema nou de traçabilitat.

- Abans de comparar temps, verificar mateixes definicions i distribució de
  classificacions, i comparar els modes amb toleràncies justificades pel
  refinament; no exigir igualtat bit a bit dels autovalors.
- Si apareixen canvis de classificació, especialment prop del llindar modal,
  investigar-los abans de presentar les execucions com a equivalents.
- Si hi ha timeout, OOM o error, no calcular speedup d'una execució incompleta
  com si fos equivalent a una de completa.
- Si el temps d'arrencada o la falta de tasques domina, aturar l'ampliació de
  nodes. No assumir que 20 nodes és millor ni créixer només per tenir una corba.
- La suma de costos de worker no és una mesura d'ús efectiu de CPU: els temps
  inclouen esperes internes, càrrega de models i possible I/O.
- Un possible workflow amb tasques separades per etapa requerirà una
  comparació pròpia amb la versió actual, sobre els mateixos casos i criteris.
  Encara no està implementat ni s'ha mesurat cap benefici.


## Interpretació dels resums del mestre

Es pot generar un resum JSON amb `validation.benchmark_report`. Cal indicar
els IDs exactes en el mateix ordre d'enviament i una parella BD/log per
execució. Exemple del pilot de cinc casos:

```bash
python3 -m validation.benchmark_report --ids 13,104,1,176,229 \
  --run outputs/validation/ieee118_dominant_compss_yZmnVCVe/pilot.db \
        outputs/logs/compss/compss-49829193.out
```

Repetir `--run BD LOG` per comparar més execucions de la mateixa càrrega. El
resum creua les definicions, els estats i els diagnòstics, i dona la distància
entre els exponents quan cada execució en retorna un. Conserva els temps i
les mètriques modals per cas. En un log parcial només compta el prefix d'IDs
amb transacció confirmada, perquè les còpies de les BD porten files històriques.
El temps de paret i el consum reservat es recuperen de Slurm per separat.
El resum no fixa una equivalència modal universal ni calcula speedup si
dues càrregues poden diferir en cobertura o qualitat.

`PROCESS_PERFORMANCE` inclou `selected`, `submitted`, `committed`,
`committed_batches`, `batch_size` i `completed`, a més dels temps
`load_definitions_s`, `submit_s`, `wait_results_s`, `persist_results_s` i
`processing_total_s`. És un únic resum al final del processament, també si
una excepció s'escapa: només els lots confirmats incrementen `committed`.
No es converteix una execució parcial en una mesura comparable d'èxit.

El total també inclou comptatge, alliberament de futures, logs i cost dels
mateixos temporitzadors; la suma de les quatre etapes no ha de coincidir
exactament amb el total. Les etapes es mesuren al mestre, mentre que els
workers poden calcular simultàniament. Amb els dummies locals, el càlcul
s'executa a la crida de tasca i queda inclòs a `submit_s`; això no és
sobrecost de scheduling distribuït.

`RISK_PERFORMANCE` es publica quan s'intenten generar informes, amb
`completed` i `risk_reports_s`; amb `--skip-risk` no es genera. Si no hi ha
IDs seleccionats, no hi ha processament ni resum `PROCESS_PERFORMANCE`,
encara que es puguin generar informes. Aquests resums no substitueixen
`sacct` o les traces per mesurar tot el runtime.
