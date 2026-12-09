# Comandes útils (MareNostrum 5)

## Què tinc disponible?

### Versions de COMPSs

```bash
module available COMPSs
# COMPSs/3.3   COMPSs/3.3.1   ...   COMPSs/3.4   COMPSs/release(default)
```

### Particions i nodes (quants n'hi ha i l'estat)

```bash
sinfo                        # visió general de particions i nodes
sinfo -N                     # per node (estat: idle/mix/allocated)
scontrol show partitions     # particions, nodes i cores de cadascuna
scontrol show partition <nom>   # detall d'una partició concreta
```

### Cues i QOS

```bash
bsc_queues                   # visió general de cues/QOS (comanda pròpia del BSC)
```

### Límits del QOS gp_bsccs (nº CPU, walltime, nº jobs)

```bash
sacctmgr show qos name=gp_bsccs format=Name,MaxTRESPerJob,MaxTRESPerNode,MaxWall,MaxSubmitJobs
#      Name       MaxTRES MaxTRESPerNode     MaxWall MaxSubmit
#  gp_bsccs cpu=28000,no+                 2-00:00:00       366
```

### Els teus comptes i QOS associats

```bash
sacctmgr show associations user=$USER format=Account,User,QOS,Partition
```

## Els teus jobs

```bash
squeue -u $USER              # jobs en cua / corrent
scontrol show job <jobid>    # detall d'un job (nodes assignats, motiu de pendència)
scancel <jobid>              # cancel·lar un job
```

## Consultar els logs de COMPSs

### Logs generals al disc compartit

El pipeline desa els logs a `outputs/logs/compss/` per defecte. Les proves de
validació poden usar una carpeta pròpia. Per exemple, per al job `49205372`:

```bash
TASK_LOG_DIR="$PWD/outputs/validation/ieee118_base_case/modal_balanced_20261118/logs"
tail -n 40 "$TASK_LOG_DIR/compss-49205372.out"
tail -n 40 "$TASK_LOG_DIR/compss-49205372.err"
```

`scontrol show job 49205372` mostra els camps `StdOut`, `StdErr`, `WorkDir` i
`NodeList` si no sabem quina carpeta s'ha utilitzat. Els fitxers del runtime
també poden ser a `.COMPSs/49205372/` dins la carpeta de logs. Els logs
generals poden no contenir encara la sortida de la tasca Python.

### Sortida de les tasques al disc local del node

Amb `--worker_working_dir=local_disk`, els workers escriuen al scratch del
node de càlcul. Aquesta ruta no és accessible directament des del login.
Mentre el job està en execució, podem consultar-la amb un pas `srun` dins
de la seva assignació. Això no envia un job nou ni reserva nodes addicionals.

Exemple comprovat per al job `49205372`:

```bash
TASK_JOB_ID=49205372
TASK_WORKER_LOG="/scratch/tmp/49205372/8310bc06-d7ad-4385-ba9f-5820609259a9/gs06r1b01-ib0/jobs/job1_NEW.out"

srun --jobid="$TASK_JOB_ID" --overlap -N1 -n1 --cpus-per-task=1 \
  tail -n 40 "$TASK_WORKER_LOG"

# Errors de la mateixa tasca:
srun --jobid="$TASK_JOB_ID" --overlap -N1 -n1 --cpus-per-task=1 \
  tail -n 40 "${TASK_WORKER_LOG%.out}.err"
```

Cal substituir l'ID i la ruta en altres execucions: l'UUID, el node i el nom
de la tasca poden canviar. Per buscar els fitxers dins el scratch d'un job:

```bash
TASK_JOB_ID=49205372
srun --jobid="$TASK_JOB_ID" --overlap -N1 -n1 --cpus-per-task=1 \
  bash -c 'rg --files --hidden --no-ignore "/scratch/tmp/$1" | rg "/jobs/.*\.(out|err)$"' \
  _ "$TASK_JOB_ID"
```

En un job multinode, afegeix `--nodelist=NOM_DEL_NODE` a `srun` per consultar
el node on s'executa el worker que interessa. L'espai local es pot netejar
quan acaba el job; convé conservar al disc compartit els logs necessaris.

### Comprovar activitat i etapa

```bash
squeue -j 49205372
sstat -a -j 49205372 --format=JobID,AveCPU,MaxRSS
sacct -j 49205372 --format=JobID,State,Elapsed,ExitCode
```

El consum de CPU pot correspondre al pas `.1` dels workers, mentre `.batch`
només gestiona el llançament. CPU activa no implica convergència. A la
validació `base_case.py`, els missatges `base_case:` distingeixen construcció,
captura temporal i càlcul de modes; el missatge de captura s'imprimeix abans
de preparar el solver, així que també pot incloure cost de compilació.

## Repartició de cores a COMPSs

Amb `enqueue_compss` (vegeu `pycompss_mn.sh`):

- `--num_nodes=N` → nodes demanats.
- `--cpus_per_node=C` → cores per node (GPP: 112/node).
- `COMPUTING_UNITS` (a `main.py`, `@constraint(computing_units=...)`) → cores que
  ocupa **cada tasca**.

Les tasques que corren alhora per node són `cpus_per_node / computing_units`:

| num_nodes | cpus_per_node | computing_units | tasques/node | tasques totals en paral·lel |
|-----------|---------------|-----------------|--------------|-----------------------------|
| 1         | 112           | 1               | 112          | 112                         |
| 20        | 112           | 1               | 112          | 2240                        |
| 20        | 112           | 8               | 14           | 280                         |
| 20        | 8             | 1               | 8            | 160                         |

> Nota: el càlcul de VeraGrid és **monofil**, així que `computing_units=1` és
> el més eficient en CPU. Puja `computing_units` (o baixa `cpus_per_node`)
> només si vols limitar la concurrència (p. ex. per memòria).
