# Probabilistic contingencies

A VeraGrid workflow for N−1 and N−2 power system contingency analysis. It checks network connectivity, balanced power flow and small-signal stability using electromagnetic transient (EMT) models and Floquet analysis. It reports component vulnerability and keeps unresolved outcomes visible.

## Setup

Use Python 3.12 and run these commands from the repository root. The
submodules use GitHub SSH URLs, so the checkout needs SSH access to the
referenced repositories.

```bash
git submodule update --init --recursive
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

To initialize the public submodules over HTTPS, use
`git -c url.https://github.com/.insteadOf=git@github.com: submodule update --init --recursive`
as the first setup command.

The local launcher runs tasks in series. The MareNostrum launcher loads Python and COMPSs through the cluster modules and uses the project virtual environment.

## Run the pipeline

Use `local_exec.sh` for local work and `pycompss_mn.sh` from a MareNostrum login node. Both accept the same pipeline arguments. Set the default grid in `config.py` or pass `--grid` for a new catalogue. A fresh database path keeps the comparison independent of previous results.

```bash
./local_exec.sh --n2-conditioned
```

The default network is IEEE 9. A full run creates the output directories and
catalogue, processes the cases, generates the report, and writes the direct
static census and rankings. With
`CLEAR_DB_ON_START=True`, preprocessing replaces the selected database. Use
`--preprocess` to create the catalogue only and `--pending` to resume an
existing database.

```bash
./local_exec.sh --db outputs/databases/ieee9_example.db --pending --n2-conditioned
./local_exec.sh --db outputs/databases/ieee9_example.db --ids 13 --skip-risk
```

`--ids` selects individual cases from the existing catalogue. `--all` reprocesses all cases. To debug a case, add `--debug` as the first argument to `local_exec.sh`. You can select an interpreter with `PYTHON_BIN`.

### MareNostrum

The launcher accepts environment variables for the Slurm queue, wall-time limit and resources. Use the debug queue for small tests and configure larger runs for your allocation. The cluster setup and launcher settings are documented in the [MareNostrum guide](docs/bsc.md).

This example runs the screened IEEE 118 workflow in a fresh directory:

```bash
mkdir -p "$PWD/outputs/validation"
run=$(mktemp -d "$PWD/outputs/validation/ieee118_XXXXXXXX")
LOG_DIR="$run" VERAGRID_EMT_INIT_CACHE_DIR="$run/emt_init_cache" \
MPLBACKEND=Agg MPLCONFIGDIR="$run/matplotlib" \
./pycompss_mn.sh \
  --grid "$PWD/stability_analysis/stability_analysis/data/raw/IEEE118busNREL.raw" \
  --db "$run/results.db" --risk-out "$run/risk_analysis" \
  --static-census-out "$run/static_census" \
  --n2-conditioned --pilot-dominant --batch-size 1
```

To resume this run, use the same database and report paths, replace `--grid` with `--pending`, and keep the same analysis options. The installed COMPSs launcher splits path arguments containing spaces. For the default IEEE 9 grid, leave out `--grid`.

### Screening and direct assessment

Each case starts from the original grid and disconnects the selected components. The workflow retains the reference bus, setpoints and model parameters. It checks connectivity before the balanced power flow, and proceeds to EMT and Floquet analysis when the preceding stages succeed.

With `--n2-conditioned`, the workflow evaluates and stores N−1 outcomes before it selects N−2 simulations. A pair inherits a confirmed failure from either single outage. If a single outage remains unresolved and the pair has no confirmed failure to inherit, the pair stays unresolved. Pairs whose two single outages pass proceed to direct evaluation. Use `--ids` to assess a specific pair directly, including one previously classified by screening.

`--pilot-dominant` uses the one-mode Floquet calculation for N−1 in a conditioned run. It records confirmed growth and leaves inconclusive results unresolved. Eligible N−2 simulations use the standard modal calculation.

Each worker returns its result to the master, which writes the SQLite database in batches. `--batch-size` sets the number of results per transaction. Keep one pipeline writer per database. Completed transactions remain available after an interruption.

## Reports and modal inspection

| Output | Default location |
| --- | --- |
| Contingency database | `outputs/databases/results_<grid>.db` |
| Vulnerability report | `outputs/plots/risk_analysis/<database-stem>/` |
| PyCOMPSs logs | `outputs/logs/compss/` |

The pipeline reports on the entire selected database after processing. `--risk-out DIR` sets the report directory and `--skip-risk` skips report generation. Use `LOG_DIR` to set the PyCOMPSs log directory. See the [outputs guide](outputs/README.md) for the file layout.

The reporting stage writes `risk_report.md` automatically. The English report
shows N−1 and N−2 outcomes, the reasons recorded for failures and unresolved
cases, and component rankings with index bounds and diagnostic coverage.

The same directory contains the English SVG plots (`risk_*.svg`), component results (`<grid>_risk_index.csv`), individual cases (`<grid>_scenarios.csv`), and machine-readable counts and coverage (`<grid>_summary.json`). The prefix comes from the network filename, with spaces replaced by underscores. For example, `IEEE 9 Bus.gridcal` produces `IEEE_9_Bus_risk_index.csv`. The main index counts every case involving an element equally and also shows N−1 and N−2 separately. Unresolved cases give an interval. An optional `--failure-rates FILE` with the columns `type,index,failure_rate` adds a supplementary weighted N−2 result. Components without a supplied weight use a unit weight in that supplementary result.

Regenerate the IEEE 9 report from its existing database:

```bash
python risk_analysis.py --db outputs/databases/results_IEEE_9_Bus.db
```

This writes to `outputs/plots/risk_analysis/results_IEEE_9_Bus/`. The standalone reporting command accepts `--out DIR` and can recover names and codes for a legacy database with `--grid PATH`.

Inspect the Floquet modes stored for a contingency and optionally save a plot:

```bash
python modal_analysis.py 2 \
  --db outputs/databases/results_IEEE_9_Bus.db \
  --no-show --save outputs/plots/modal_analysis/ieee9_2.svg
```

Replace `2` with a contingency ID from the selected database. With `--no-show` alone, the command prints the diagnosis and the stored modes. Both reporting tools read the database in read-only mode.

## Direct static census and criticality ranking

Full runs with `local_exec.sh` evaluate every catalogue case directly
after generating the risk report. The census writes `ranking.csv`,
`ranking.svg`, `interactions.svg` and `frequency_impact.svg` in a
`static_census/` subdirectory of
the report directory. Repeated runs create a new census directory.
Use `--skip-static-census` to omit this phase.

On MareNostrum and for local runs that resume or select existing cases,
use `--static-census-out DIR` to include this phase. Choose a fresh
census directory and include the census time in the job allocation.

The static census checks islanding, balanced power flow, voltage limits
relative to the base case and branch loading where ratings are available.
The same census can also run on an existing catalogue:

Run a small test with `--ids`. Run the full IEEE 118 census on a compute node with the project environment active:

```bash
mkdir -p "$PWD/outputs/validation"
run=$(mktemp -d "$PWD/outputs/validation/census_XXXXXXXX")
python -m validation.static_census --db /absolute/path/to/results.db --out "$run"
python -m validation.plot_criticality --census "$run" --out "$run/ranking.svg"
```

The census writes `cases.csv`, `elements_n1.csv`, `elements_n2.csv` and
`summary.json`. The ranking command requires a complete census and writes
the SVG and `ranking.csv`, with one row per component:

- `index_lower` gives the fraction of cases with an observed static problem.
  `index_upper` includes cases whose outcome is unresolved.
- `n1` gives the single-outage outcome. `n2_problems` and `n2_cases` give
  the problematic and total double outages involving the component.
- `worst_partner` and `worst_case_id` identify a double outage selected by
  outcome priority: islanding, power-flow nonconvergence, then a new voltage
  violation. For islanding, `worst_impact` gives nominal demand outside the
  reference island in MW. For a new voltage violation, it gives the number
  of buses with new violations. The measurements have separate units.

Use `--view interactions` for the plot restricted to pairs whose single
outages both pass the static checks. Use `--view frequency-impact` to
plot the static index against the largest nominal demand separation
observed in a double outage involving each component. The pipeline
generates this graph automatically with the complete static assessment.

## Build the paper

The artwork in `paper/figures/` is stored as SVG. From `paper/`, install
CairoSVG in a separate environment and build with `latexmk` and pdfLaTeX:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install CairoSVG
latexmk -pdf main.tex
```

CairoSVG requires the system Cairo library. The LaTeX build generates
the vector PDF figures from their SVG sources as local build files.
To build the presentation from `paper/slides/`, run
`latexmk -r ../.latexmkrc -pdf presentacio.tex`.

## Project layout and tests

| Path | Purpose |
| --- | --- |
| `main.py`, `config.py` | Pipeline entry point, default network and paths |
| `contingencies/` | Contingency calculations, diagnostics and database storage |
| `validation/` | Numerical checks, direct static census and ranking plots |
| `paper/` | Manuscript, figures and presentation |
| `docs/` | Model and cluster documentation |
| `grids/` | Additional input networks |
| `outputs/` | Generated databases, logs and reports |

To run the lightweight test suite:

```bash
python -m unittest discover -s tests -v
```

Use `./validation/run_base_case.sh 9` or `./validation/run_base_case.sh 118` to check the base case on MareNostrum. The base-case validator writes its own results and reads the supplied grid.
